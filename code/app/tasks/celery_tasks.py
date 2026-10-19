"""Adım 15 — Arka plan görevleri: acil kuyruk (miss + marj kapısından geçmeyen istekler).

compute_shap_task(message): mesajdaki tam ham x_model için GERÇEK TreeSHAP'ı hesaplar, sonucu sonuç
deposuna ("final" alanı) ve dedup önbelleğine yazar. Kullanıcı bunu GET /explanation/{request_id}
ile alır.

Worker süreci model ve TreeSHAP motorunu bir kez yükler (worker_process_init; prefork'ta her alt
süreç fork'tan SONRA yükler — XGBoost/OpenMP durumu fork'la kopyalanmaz). İndeks, önişleyici ve
pandas worker'da gerekmez: mesaj zaten modelin girdisini taşıyor (K6).

Adım 16: preliminary_shap dolu mesajlar (doğrulama) ve tutarsızlık ölçümü bu dosyaya eklenecek.
"""
import logging
import socket
import time

from celery.signals import worker_process_init

from app.tasks.celery_app import URGENT_TASK, app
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


@worker_process_init.connect
def _preload(**_):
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
