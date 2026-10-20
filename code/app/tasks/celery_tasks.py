"""Adım 15 — Arka plan görevleri: acil kuyruk (miss + marj kapısından geçmeyen istekler).

compute_shap_task(message): mesajdaki tam ham x_model için GERÇEK TreeSHAP'ı hesaplar, sonucu sonuç
deposuna ("final" alanı) ve dedup önbelleğine yazar. Kullanıcı bunu GET /explanation/{request_id}
ile alır.

Worker süreci model ve TreeSHAP motorunu bir kez yükler (worker_process_init; prefork'ta her alt
süreç fork'tan SONRA yükler — XGBoost/OpenMP durumu fork'la kopyalanmaz). İndeks, önişleyici ve
pandas worker'da gerekmez: mesaj zaten modelin girdisini taşıyor (K6).

verify_batch_task(batch, dispatched_at) (adım 16): ön açıklama sunulan isteklerin TOPLU doğrulaması.
Tek TreeSHAP çağrısıyla gerçek açıklamalar hesaplanır, gösterilen ön açıklamayla karşılaştırılır
(app.core.explanation_metrics.discrepancy — adım 13 ile aynı tanım), sonuç kaydın "verification" alanına
yazılır; ana neden değiştiyse bildirim akışına olay eklenir; ağaç başına sayaçlar artırılır. Bunların
hepsi TEK Redis pipeline'ında (ek gidiş-dönüş yok; adım 16 ölçümü).

dispatch_verifications_task() (adım 17): Beat'in periyodik tetiklediği kilitli sevkiyat turu
(app.tasks.verification.dispatch_verifications). Ayrı kuyrukta (shap.dispatch), modeli YÜKLEMEYEN hafif bir
worker'da çalışır: o worker FASTXAI_WORKER_ROLE=dispatch ile açılır ve ön yükleme atlanır.
"""
import logging
import os
import socket
import time

from celery.signals import worker_process_init

from app.tasks.celery_app import DISPATCH_TASK, URGENT_TASK, VERIFY_TASK, app
from app.tasks.serialization import pack_vector, parse_shap_message

log = logging.getLogger(__name__)


class WorkerState:
    """Bir worker sürecinin kalıcı durumu: model, TreeSHAP motoru, sonuç deposu, dedup."""

    def __init__(self, config=None):
        from app.config import load_config
        from app.models.xgboost_model import XGBModel, model_dir
        from app.tasks.result_store import DedupCache, RedisResultStore
        from app.tasks.shap_engine import ShapEngine

        t0 = time.perf_counter()
        self.config = config or load_config()
        model = XGBModel.load(model_dir(self.config))
        self.engine = ShapEngine.from_config(model, self.config)
        self.model_version = model.version
        self.feature_names = model.feature_names
        self.store = RedisResultStore.from_config(self.config)
        self.dedup = DedupCache.from_config(self.config)
        self.hostname = socket.gethostname()
        log.info("worker hazır: model %s, %.2f s", self.model_version, time.perf_counter() - t0)


_state: WorkerState | None = None


def worker_state() -> WorkerState:
    global _state
    if _state is None:
        _state = WorkerState()
    return _state


ROLE_ENV = "FASTXAI_WORKER_ROLE"


@worker_process_init.connect
def _preload(**_):
    if os.environ.get(ROLE_ENV) == "dispatch":
        return              # sevkiyat worker'ı model/TreeSHAP kullanmaz (adım 17)
    worker_state()          # ilk görev yükleme süresini ödemesin


def run_compute(message: dict, state: WorkerState) -> dict:
    """Görevin gövdesi (Celery'den bağımsız; testler doğrudan çağırır)."""
    from app.tasks.shap_engine import top_reasons

    started = time.time()
    msg = parse_shap_message(message)
    rid = msg["request_id"]
    if msg["model_version"] != state.model_version:
        # Eski modelle kuyruğa girmiş istek yeni modelle açıklanmaz (spec §8 sürüm kuralı)
        final = {"status": "failed", "error": f"model_version uyuşmazlığı: mesaj {msg['model_version']}, "
                                              f"worker {state.model_version}", "completed_at": time.time()}
        state.store.set_final(rid, final)
        log.error("istek %s: %s", rid, final["error"])
        return final

    x = msg["x_model"]
    t = time.perf_counter()
    shap_true = state.engine.explain(x)[0]
    treeshap_s = time.perf_counter() - t
    reasons = top_reasons(shap_true, x, state.feature_names, state.config.api.top_k)
    final = {"status": "done", "shap": pack_vector(shap_true), "top_reasons": reasons,
             "tree_kind": msg["tree_kind"], "worker": state.hostname,
             "enqueued_at": msg["enqueued_at"], "started_at": started, "completed_at": time.time(),
             "timings_ms": {"queue_wait": round((started - msg["enqueued_at"]) * 1e3, 3),
                            "treeshap": round(treeshap_s * 1e3, 3)}}
    state.store.set_final(rid, final)
    if state.dedup is not None:
        state.dedup.set(state.dedup.key(x, state.model_version),
                        {"shap": final["shap"], "top_reasons": reasons, "source_request_id": rid})
    return final


@app.task(name=URGENT_TASK, ignore_result=True)
def compute_shap_task(message: dict) -> None:
    run_compute(message, worker_state())


def run_verify(batch: list[dict], state: WorkerState, dispatched_at: float | None = None) -> list[dict]:
    """Toplu doğrulamanın gövdesi (Celery'den bağımsız; testler doğrudan çağırır). Döner: kayıtlar."""
    import numpy as np

    from app.tasks.shap_engine import top_reasons
    from app.tasks.verification import metrics_key
    from app.core.explanation_metrics import discrepancy

    started = time.time()
    cfg = state.config.verification
    msgs = [parse_shap_message(m) for m in batch]
    good = [m["model_version"] == state.model_version and m["preliminary_shap"] is not None for m in msgs]
    ok = [m for m, g in zip(msgs, good) if g]
    bad = [m for m, g in zip(msgs, good) if not g]
    out = []
    pipe = state.store.r.pipeline(transaction=True)              # kayıt + sayaç + bildirim birlikte
    if ok:
        X = np.vstack([m["x_model"] for m in ok])
        P = np.vstack([m["preliminary_shap"] for m in ok])
        t = time.perf_counter()
        S = state.engine.explain(X)                               # TEK çağrı, bütün toplu iş (spec §4.1)
        per_item_ms = (time.perf_counter() - t) * 1e3 / len(ok)
        d = discrepancy(P, S, k=state.config.api.top_k)
        done_at = time.time()
        names = state.feature_names
        for i, m in enumerate(ok):
            top1_changed = bool(d["top1_changed"][i])
            rec = {"status": "done", "shap": S[i].astype(np.float32).tobytes(),
                   "top_reasons": top_reasons(S[i], m["x_model"], names, state.config.api.top_k),
                   "was_updated": top1_changed and bool(cfg.notify_on_top1_change),
                   "discrepancy": {"top1_changed": top1_changed,
                                   "topk_set_changed": bool(d["topk_set_changed"][i]),
                                   "topk_order_changed": bool(d["topk_order_changed"][i]),
                                   "cosine": round(float(d["cosine"][i]), 6),
                                   "kendall_tau": round(float(d["kendall_tau"][i]), 6),
                                   "rmse": round(float(d["rmse"][i]), 6)},
                   "preliminary_top1": names[int(np.abs(P[i]).argmax())],
                   "final_top1": names[int(np.abs(S[i]).argmax())],
                   "tree_kind": m["tree_kind"], "worker": state.hostname, "batch_size": len(ok),
                   "enqueued_at": m["enqueued_at"], "dispatched_at": dispatched_at,
                   "started_at": started, "completed_at": done_at,
                   "timings_ms": {"verification_lag": round((done_at - m["enqueued_at"]) * 1e3, 3),
                                  "treeshap_per_item": round(per_item_ms, 4)}}
            key = state.store.key(m["request_id"])
            pipe.hset(key, "verification", packb_record(rec))
            pipe.expire(key, state.store.ttl)
            mk = metrics_key(state.config, m["tree_kind"])
            pipe.hincrby(mk, "n_verified", 1)
            pipe.hincrbyfloat(mk, "sum_cosine", rec["discrepancy"]["cosine"])
            for c in ("top1_changed", "topk_set_changed", "topk_order_changed"):
                if rec["discrepancy"][c]:
                    pipe.hincrby(mk, f"n_{c}", 1)
            if rec["was_updated"]:                                  # "açıklamanız güncellendi"
                pipe.xadd(cfg.notification_stream,
                          {"request_id": m["request_id"], "tree_kind": m["tree_kind"],
                           "preliminary_top1": rec["preliminary_top1"], "final_top1": rec["final_top1"],
                           "ts": f"{done_at:.6f}"},
                          maxlen=cfg.notification_maxlen, approximate=True)
            out.append(rec)
    for m in bad:                                                   # sürüm uyuşmazlığı (spec §8)
        rec = {"status": "failed", "completed_at": time.time(),
               "error": (f"model_version uyuşmazlığı: mesaj {m['model_version']}, worker {state.model_version}"
                         if m["model_version"] != state.model_version else "ön açıklama yok")}
        key = state.store.key(m["request_id"])
        pipe.hset(key, "verification", packb_record(rec))
        pipe.expire(key, state.store.ttl)
        pipe.hincrby(metrics_key(state.config, m["tree_kind"]), "n_failed", 1)
        out.append(rec)
        log.error("doğrulama %s: %s", m["request_id"], rec["error"])
    pipe.execute()
    return out


def packb_record(rec: dict) -> bytes:
    from app.tasks.serialization import packb
    return packb(rec)


@app.task(name=VERIFY_TASK, ignore_result=True)
def verify_batch_task(batch: list[dict], dispatched_at: float | None = None) -> None:
    run_verify(batch, worker_state(), dispatched_at)


# ------------------------------------------------------------------ sevkiyat (adım 17)
_dispatch_broker = None


def dispatch_broker():
    """Sevkiyat worker'ının broker bağlantısı (bir kez kurulur; model yüklenmez)."""
    global _dispatch_broker
    if _dispatch_broker is None:
        from app.config import load_config
        from app.tasks.result_store import broker_url, redis_client
        cfg = load_config()
        _dispatch_broker = (redis_client(broker_url(cfg), cfg), cfg)
    return _dispatch_broker


@app.task(name=DISPATCH_TASK, ignore_result=True)
def dispatch_verifications_task() -> dict:
    from app.tasks.verification import dispatch_verifications
    broker, cfg = dispatch_broker()
    tick = dispatch_verifications(broker, app, cfg)
    if tick["overdue"]:
        log.warning("sevkiyat: son tarihi geçen %d kayıt koşulsuz sevk edildi", tick["overdue"])
    return tick
