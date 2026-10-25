"""Adım 17 — Kilitli periyodik sevkiyatın ölçümü (gerçek Redis + gerçek worker'lar + gerçek Beat).

Önce yalnızca iki Redis çalışmalı:  python -m app.tasks.redis_local start
Worker'ları, sevkiyat worker'ını ve Beat'i BU BETİK açıp kapatır (çalışan worker varsa durur).
Çalıştırma: .venv/bin/python -m benchmark.dispatch_check            (~30 dk; makine bu sürede kullanılmamalı)
            .venv/bin/python -m benchmark.dispatch_check quick      (kısa profil; yalnızca deneme/kalibrasyon)
            .venv/bin/python -m benchmark.dispatch_check --peak 660 (tepe hızı farklı; adım 21: Docker kapasitesine göre
                                                                      ayarlı profil, config docker.dispatch_calibrated_peak)
            .venv/bin/python -m benchmark.dispatch_check resummarize (ölçümsüz, kayıtlı veriden özet)

Deney 1–3 (aynı istek dizisi, aynı zaman çizelgesi; tepe/durgunluk profili; üç koşul):
  C0 "dogrulama_kapali"      : verification_rate 0 → doğrulama işi yok (acil hattın referansı)
  C1 "geri_basinc_acik"      : sistemin kendisi (verification_rate 1, urgent_depth_threshold config'teki)
  C2 "geri_basinc_kapali"    : ablation — doğrulama açık, eşik çok büyük (acil kuyruk ne kadar derin olursa
                               olsun taze doğrulama sevk edilir)
  Her istek için: ilk yanıt, yol (ön açıklama / bekleyen), bekleyenlerde açıklamanın hazır olması (acil hat),
  ön açıklamalarda doğrulama gecikmesi ve son tarihi geçip geçmediği. 0,25 sn'de bir anlık görüntü: kuyruk
  derinlikleri, bekleyen doğrulama, rol başına CPU (Redis süreçleri dahil). Her sevkiyat turunun özeti.
Deney 4 (kilit): bekleyen doğrulamalar kümesine 4 eşzamanlı sevkiyatçı, kilitli ↔ kilitsiz (aynı mantık),
  gerçek Celery gönderimi (atılabilir bir kuyruğa), deneme başına çift işlenen kayıt sayısı.

SÜRELER KISALTILIR (koşullara yazılır): Beat aralığı 1 sn (sistemde 5 sn), son tarih 60 sn (sistemde 24 sa).
Tek acil worker kullanılır: tek istemci 4 acil worker'ı doyuramıyor (adım 15); tepede acil kuyruğun birikmesi
ve geri basıncın devreye girmesi ancak böyle gözlenebiliyor.

Yük rejimi (ikinci tasarım, kullanıcı kararı adım 17): ilk ölçümde tepe 700 istek/sn × 20 sn idi; acil hatta
gelen iş (~382/sn) tek worker kapasitesini (~300/sn) aştı, kuyruk durgun dönemde de boşalmadı ve doğrulamaların
%81'i 15 sn'lik ölçüm son tarihine takıldı (yük kaydırılamadı). Bu veri "aşırı yük senaryosu" olarak
step17_overload_* dosyalarında duruyor. Şimdi tepe 600 istek/sn × 15 sn (acil kuyruk tepede birikir, durgunda
boşalır; istemciye de pay kalır) ve son tarih aşırı yükten uzun (60 sn).

Arka plan yükü denetimi (ilk ölçümde 3.–4. koşumlarda ~3,5 çekirdeklik DIŞ yük bulundu): her koşumdan önce
COOLDOWN_SECONDS soğuma, ardından sistem CPU'su BG_IDLE_SECONDS boyunca BG_IDLE_MAX'ın altına inene kadar beklenir.
Koşum sırasında bizim süreçlerimiz (worker'lar, Beat, API+istemci, iki Redis) dışındaki CPU ortalaması BG_RUN_MAX'ı
aşarsa koşum geçersiz sayılır ve bir kez tekrarlanır; geçersiz denemeler de veride (valid=False) durur, özete girmez.

Uyku: ölçüm `caffeinate -dimu` altında çalıştırılmalı (pil ile sistem uykusu 1 dk; ilk tam deneme uykuya
takıldı). Anlık görüntüler arasında MAX_SNAPSHOT_GAP_S'den uzun boşluk olan koşum geçersiz sayılır.
  FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.dispatch_check

Çıktılar (yalnızca VERİ; görseller benchmark.generate_reports step17 ile, bu betik sonunda çağrılır):
  results/step17_beat_sevkiyat/data/  step17_requests.csv.gz, step17_snapshots.csv, step17_dispatch_ticks.csv,
                                      step17_lock_check.csv, step17_dispatch.json (özet + koşullar)
"""
import json
import logging
import os
import platform
import sys
import threading
import time

import numpy as np
import pandas as pd

from app.config import load_config, write_variant
from benchmark.report_style import git_info

log = logging.getLogger(__name__)
STEP_SLUG = "step17_beat_sevkiyat"

FULL_PROFILE = [("durgun", 20, 100), ("tepe", 15, 600), ("durgun", 25, 100), ("tepe", 15, 600), ("durgun", 35, 100)]
QUICK_PROFILE = [("durgun", 10, 100), ("tepe", 15, 600), ("durgun", 25, 100)]
MEASURE = {"dispatch_interval_seconds": 1, "max_verification_delay_seconds": 60}
COOLDOWN_SECONDS = 30            # koşumlar arası boşta bekleme
BG_IDLE_MAX, BG_IDLE_SECONDS, BG_WAIT_MAX = 15.0, 5, 180   # koşum öncesi: sistem CPU %'si ≤ 15, art arda 5 sn
BG_RUN_MAX = 18.0                # koşum sırasında bizim dışımızdaki CPU ortalaması (sistem %'si) üst sınırı
MAX_RETRIES = 1                  # geçersiz koşum en fazla bu kadar tekrarlanır
MAX_SNAPSHOT_GAP_S = 2.0         # anlık görüntüler arası en büyük boşluk; aşılırsa makine uyumuş/durmuş → geçersiz
URGENT_WORKERS, VERIFY_WORKERS = 1, 1
SNAPSHOT_SECONDS = 0.25
CONDITIONS = [  # ad, doğrulama oranı, acil derinlik eşiği (None = config'teki)
    ("dogrulama_kapali", 0.0, None),
    ("geri_basinc_acik", 1.0, None),
    ("geri_basinc_kapali", 1.0, 10 ** 9),
]
# Sıra etkisini dengelemek için koşullar iki kez, ters sırayla koşulur (ABC, CBA): bu makinede gecikme
# makinenin o anki durumuna bağlı (adım 15 bulgusu); ilk denemede ilk koşul belirgin biçimde yavaş çıktı.
ORDER = [0, 1, 2, 2, 1, 0]
LOCK_TRIALS, LOCK_DISPATCHERS, LOCK_PENDING = 20, 4, 2000


def pct(v) -> dict:
    a = np.asarray(v, dtype=float)
    a = a[~np.isnan(a)]
    if len(a) == 0:
        return {"n": 0}
    p50, p95, p99 = np.percentile(a, [50, 95, 99])
    return {"n": int(len(a)), "p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3),
            "max": round(float(a.max()), 3), "mean": round(float(a.mean()), 3)}


def schedule(profile) -> pd.DataFrame:
    """Deterministik geliş çizelgesi: her dilimde eşit aralıklı istekler (bütün koşullarda aynı)."""
    rows, t0 = [], 0.0
    for seg_i, (kind, dur, rate) in enumerate(profile):
        n = int(dur * rate)
        for k in range(n):
            rows.append({"sched_t": t0 + k / rate, "segment": seg_i, "phase": kind, "target_rate": rate})
        t0 += dur
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ anlık görüntüler
class Sampler(threading.Thread):
    def __init__(self, broker, config, t0_wall: float, pids: dict):
        import psutil
        super().__init__(daemon=True)
        self.r, self.cfg, self.t0, self.rows, self.stop_ev = broker, config, t0_wall, [], threading.Event()
        self.procs = {}
        for name, pid in {**pids, "api_istemci": None}.items():
            try:
                p = psutil.Process(pid) if pid else psutil.Process()
                p.cpu_percent(None)
                self.procs[name] = p
            except Exception:
                pass
        psutil.cpu_percent(None)
        self.psutil = psutil

    def run(self):
        q, key = self.cfg.queues, self.cfg.verification.pending_key
        while not self.stop_ev.wait(SNAPSHOT_SECONDS):
            pipe = self.r.pipeline(transaction=False)
            pipe.llen(q.urgent_name); pipe.llen(q.verify_name); pipe.zcard(key)
            u, v, p = pipe.execute()
            row = {"t": time.time() - self.t0, "urgent_depth": u, "verify_depth": v, "pending": p,
                   "cpu_total": self.psutil.cpu_percent(None)}
            for name, proc in self.procs.items():
                try:
                    row[f"cpu_{name}"] = proc.cpu_percent(None)
                except Exception:
                    row[f"cpu_{name}"] = np.nan
            self.rows.append(row)


# ------------------------------------------------------------------ bir koşul
def run_condition(name, rate, threshold, base_cfg, payloads, sched, variant_dir, run: int) -> dict:
    from app.api.service import build_service
    from app.tasks import workers_local
    from app.tasks.verification import read_ticks, reset_state

    cfg = load_config()
    cfg.redis.dedup_enabled = False
    for k, v in MEASURE.items():
        setattr(cfg.queues, k, v)
    if threshold is not None:
        cfg.queues.urgent_depth_threshold = threshold
    variant = write_variant(cfg, variant_dir / f"config_step17_{name}.yaml")
    workers_local.stop(base_cfg)
    started = workers_local.start(base_cfg, URGENT_WORKERS, VERIFY_WORKERS, dispatcher=True,
                                  extra_env={"FASTXAI_CONFIG": str(variant)})
    if not all(s["alive"] for s in started) or len(started) != URGENT_WORKERS + VERIFY_WORKERS + 2:
        raise SystemExit(f"worker'lar açılamadı: {started}")
    pids = {s["name"]: s["pid"] for s in started}
    for role in ("broker", "cache"):                 # Redis süreçlerinin CPU'su da bizim yükümüz sayılır
        pf = base_cfg.path("redis_dir") / role / "redis.pid"
        if pf.exists():
            pids[f"redis_{role}"] = int(pf.read_text().strip())

    svc = build_service(cfg)
    svc.config.verification.verification_rate = rate
    r = svc.store.r
    # ısınma: ölçüme girmez (doğrulama yok), sonra durum temizlenir
    warm = []
    svc.config.verification.verification_rate = 0.0
    for f in payloads[-300:]:
        warm.append(svc.predict_and_explain(f)["request_id"])
    _wait(lambda: all((svc.store.get(x) or {}).get("final") is not None or
                      svc.store.get(x)["request"]["explanation"]["stage"] == "preliminary" for x in warm), 60)
    _delete_results(r, cfg, warm)
    reset_state(r, cfg)
    svc.config.verification.verification_rate = rate
    gate = idle_gate()                               # worker'lar boşta: soğuma + arka plan yükü düşene kadar bekle
    log.info("koşum %d: arka plan kapısı %s", run, gate)

    t0_wall = time.time()
    sampler = Sampler(r, cfg, t0_wall, pids)
    sampler.start()
    rows = []
    t0 = time.perf_counter()
    for i, s in enumerate(sched.itertuples()):
        target = t0 + s.sched_t
        while True:
            d = target - time.perf_counter()
            if d <= 0:
                break
            if d > 0.002:
                time.sleep(d - 0.001)
        sent_wall = time.time()
        ts = time.perf_counter()
        body = svc.predict_and_explain(payloads[i])
        rows.append({"idx": i, "sent_t": sent_wall - t0_wall, "first_response_ms": (time.perf_counter() - ts) * 1e3,
                     "request_id": body["request_id"], "stage0": body["explanation"]["stage"],
                     "tree_kind": body["explanation"].get("tree_kind"), "sent_wall": sent_wall})
    load_seconds = time.time() - t0_wall
    # bitişi bekle: acil sonuçlar + doğrulamalar
    rids = [x["request_id"] for x in rows]
    prelim = {x["request_id"] for x in rows if x["stage0"] == "preliminary"}

    def all_done():                                  # ön açıklamalar: doğrulama YALNIZCA oran > 0 ise beklenir
        pipe = r.pipeline(transaction=False)
        for rid in rids:
            if rid in prelim and not rate:
                continue
            pipe.hexists(svc.store.key(rid), "verification" if rid in prelim else "final")
        return all(pipe.execute())

    finished = _wait(lambda: all_done() if r.llen(cfg.queues.urgent_name) == 0 and
                     r.zcard(cfg.verification.pending_key) == 0 and r.llen(cfg.queues.verify_name) == 0 else False,
                     240 if rate else 120, poll=0.5)
    time.sleep(1.0)
    sampler.stop_ev.set()
    sampler.join()
    ticks = read_ticks(r, cfg)
    # kayıtları topla
    out = []
    for x in rows:
        rec = svc.store.get(x["request_id"]) or {}
        fin, ver = rec.get("final") or {}, rec.get("verification") or {}
        row = {k: x[k] for k in ("idx", "sent_t", "first_response_ms", "stage0", "tree_kind")}
        row["served"] = x["stage0"] == "preliminary"
        if fin:
            row.update({"urgent_ready_ms": (fin["completed_at"] - x["sent_wall"]) * 1e3,
                        "urgent_queue_wait_ms": fin["timings_ms"]["queue_wait"],
                        "urgent_treeshap_ms": fin["timings_ms"]["treeshap"]})
        if ver:
            lag = ver["completed_at"] - ver["enqueued_at"]
            row.update({"verification_status": ver["status"], "verification_lag_s": lag,
                        "dispatch_wait_s": (ver["dispatched_at"] - ver["enqueued_at"]) if ver.get("dispatched_at") else np.nan,
                        "verify_batch_size": ver.get("batch_size"),
                        "verify_done_t": ver["completed_at"] - t0_wall})
        out.append(row)
    _delete_results(r, cfg, rids)
    reset_state(r, cfg)
    df = pd.DataFrame(out).merge(sched.reset_index(names="idx"), on="idx")
    df.insert(0, "condition", name)
    df.insert(1, "run", run)
    snaps = pd.DataFrame(sampler.rows)
    snaps.insert(0, "condition", name)
    snaps.insert(1, "run", run)
    T = pd.DataFrame(ticks)
    if len(T):
        T["t"] = T["ts"] - t0_wall
        T.insert(0, "condition", name)
        T.insert(1, "run", run)
    return {"requests": df, "snapshots": snaps, "ticks": T, "load_seconds": load_seconds,
            "finished": bool(finished), "workers": sorted(pids), "threshold": cfg.queues.urgent_depth_threshold,
            "idle_gate": gate}


def idle_gate() -> dict:
    """COOLDOWN_SECONDS boşta bekler; sonra sistem CPU'su art arda BG_IDLE_SECONDS sn BG_IDLE_MAX'ın altında
    kalana kadar (en fazla BG_WAIT_MAX sn) bekler. Döner: kapıdan geçti mi, ne kadar beklendi, son değerler."""
    import psutil
    time.sleep(COOLDOWN_SECONDS)
    t, streak, last = time.time(), 0, []
    while time.time() - t < BG_WAIT_MAX:
        v = psutil.cpu_percent(interval=1.0)
        last = (last + [v])[-BG_IDLE_SECONDS:]
        streak = streak + 1 if v <= BG_IDLE_MAX else 0
        if streak >= BG_IDLE_SECONDS:
            break
    return {"passed": streak >= BG_IDLE_SECONDS, "waited_s": round(time.time() - t, 1),
            "idle_cpu_mean": round(float(np.mean(last)), 1) if last else None}


def other_cpu(S: pd.DataFrame) -> pd.Series:
    """Anlık görüntü başına bizim süreçlerimiz DIŞINDAKİ CPU (sistem %'si). psutil süreç yüzdesi çekirdek başına
    100 olduğundan çekirdek sayısına bölünür. Kalan: diğer uygulamalar + işletim sistemi."""
    import psutil
    own = [c for c in S.columns if c.startswith("cpu_") and c != "cpu_total"]
    return S.cpu_total - S[own].fillna(0).sum(axis=1) / psutil.cpu_count()


def _wait(pred, timeout, poll=0.05) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(poll)
    return False


def _delete_results(r, cfg, rids):
    for i in range(0, len(rids), 5000):
        r.delete(*[cfg.redis.result_key_prefix + x for x in rids[i:i + 5000]])


# ------------------------------------------------------------------ deney 4: kilit
class RecordingCelery:
    """Gerçek Celery gönderimi (atılabilir kuyruğa) + gönderilen kimliklerin kaydı."""

    def __init__(self, app):
        self.app, self.ids, self._lock = app, [], threading.Lock()

    def send_task(self, name, args, queue, retry=False):
        self.app.send_task(name, args=args, queue=queue, retry=retry)
        with self._lock:
            self.ids.extend(m["request_id"] for m in args[0])


def lock_experiment(base_cfg) -> pd.DataFrame:
    from app.tasks.celery_app import make_celery
    from app.tasks.result_store import broker_url, redis_client
    from app.tasks.serialization import packb, shap_message
    from app.tasks.verification import dispatch_verifications

    cfg = load_config()
    prefix = "bench:step17:"
    cfg.verification.pending_key = prefix + "pending"
    cfg.queues.dispatch_lock_key = prefix + "lock"
    cfg.queues.dispatch_tick_stream = prefix + "ticks"
    cfg.queues.verify_name = prefix + "verify"           # atılabilir kuyruk: hiçbir worker dinlemiyor
    cfg.queues.urgent_name = prefix + "urgent"
    cfg.queues.verify_queue_max_batches = 10 ** 6        # tek turda hepsi sevk edilebilsin
    r = redis_client(broker_url(cfg), cfg)
    app = make_celery(cfg)
    rng = np.random.default_rng(42)
    x = rng.normal(size=249).astype(np.float32)
    members = {}
    for i in range(LOCK_PENDING):
        m = shap_message(f"lock{i:05d}", x, "v", "accept", 1.0 + i * 1e-6, x)
        members[packb(m)] = 1.0 + i * 1e-6
    rows = []
    for trial in range(LOCK_TRIALS):
        for use_lock in (True, False):
            r.delete(cfg.verification.pending_key, cfg.queues.verify_name, cfg.queues.dispatch_tick_stream)
            r.zadd(cfg.verification.pending_key, members)
            rec = RecordingCelery(app)
            barrier = threading.Barrier(LOCK_DISPATCHERS)

            def worker():
                barrier.wait()
                dispatch_verifications(r, rec, cfg, use_lock=use_lock)
            th = [threading.Thread(target=worker) for _ in range(LOCK_DISPATCHERS)]
            t = time.perf_counter()
            for h in th:
                h.start()
            for h in th:
                h.join()
            rows.append({"trial": trial, "locked": use_lock, "dispatchers": LOCK_DISPATCHERS, "pending": LOCK_PENDING,
                         "sent": len(rec.ids), "unique": len(set(rec.ids)), "duplicates": len(rec.ids) - len(set(rec.ids)),
                         "tasks": int(r.llen(cfg.queues.verify_name)), "seconds": time.perf_counter() - t,
                         "left_pending": int(r.zcard(cfg.verification.pending_key))})
    r.delete(cfg.verification.pending_key, cfg.queues.verify_name, cfg.queues.dispatch_tick_stream,
             cfg.queues.dispatch_lock_key)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ özet
def summarize(R: pd.DataFrame, S: pd.DataFrame, T: pd.DataFrame, L: pd.DataFrame, deadline: float) -> dict:
    """by_condition: YALNIZCA geçerli koşumlar (valid sütunu yoksa hepsi); by_run: bütün denemeler."""
    R_all, S_all = R, S
    if "valid" in R:
        R, S = R[R.valid], S[S.valid]
        T = T[T.valid] if len(T) and "valid" in T else T
    out = {}
    for c, g in R.groupby("condition", sort=False):
        pend = g[~g.served]
        sv = g[g.served & g.verification_lag_s.notna()]
        tk = T[T.condition == c] if len(T) else T
        sn = S[S.condition == c]
        d = {"requests": int(len(g)), "served_share": round(float(g.served.mean()), 4),
             "first_response_ms": {"all": pct(g.first_response_ms),
                                   **{ph: pct(g[g.phase == ph].first_response_ms) for ph in ("durgun", "tepe")}},
             "urgent_ready_ms": {"all": pct(pend.urgent_ready_ms),
                                 **{ph: pct(pend[pend.phase == ph].urgent_ready_ms) for ph in ("durgun", "tepe")}},
             "urgent_queue_wait_ms": pct(pend.urgent_queue_wait_ms),
             "urgent_treeshap_ms": pct(pend.urgent_treeshap_ms),
             "max_urgent_depth": int(sn.urgent_depth.max()), "max_pending": int(sn.pending.max()),
             # koşum ve dilim başına (iki tekrar üst üste sayılmaz): istek sayısı / dilimin gerçek süresi
             "achieved_rate": {ph: round(float(g[g.phase == ph].groupby(["run", "segment"]).sent_t
                                               .agg(lambda s: (len(s) - 1) / (s.max() - s.min())).mean()), 1)
                               for ph in ("durgun", "tepe")},
             "lateness_ms": {ph: pct(((x.sent_t - x.sched_t) * 1e3).clip(lower=0))
                             for ph, x in (("all", g), ("tepe", g[g.phase == "tepe"]))}}
        if len(sv):
            d["verification"] = {"verified": int(len(sv)), "not_verified": int((g.served & g.verification_lag_s.isna()).sum()),
                                 "lag_s": pct(sv.verification_lag_s), "dispatch_wait_s": pct(sv.dispatch_wait_s),
                                 "within_deadline_share": round(float((sv.verification_lag_s <= deadline).mean()), 4),
                                 "overdue_dispatched_share": round(float((sv.dispatch_wait_s > deadline).mean()), 4),
                                 "mean_batch_size": round(float(sv.verify_batch_size.mean()), 1)}
        if len(tk):
            iv = np.concatenate([np.diff(x.ts.values) for _, x in tk.groupby("run")])
            d["ticks"] = {"n": int(len(tk)), "backpressure_ticks": int(tk.backpressure.sum()),
                          "overdue_records": int(tk.overdue.sum()), "overdue_tasks": int(tk.overdue_tasks.sum()),
                          "fresh_records": int(tk.fresh.sum()), "fresh_tasks": int(tk.fresh_tasks.sum()),
                          "lock_skipped": int((tk.lock_acquired == 0).sum()),
                          "interval_s": pct(iv), "duration_ms": pct(tk.duration_ms)}
        cpu = [k for k in sn.columns if k.startswith("cpu_")]
        d["cpu_mean_percent"] = {k[4:]: round(float(sn[k].mean()), 1) for k in cpu}
        d["cpu_other_mean_percent"] = round(float(other_cpu(sn).mean()), 1)     # bizim dışımızdaki yük (sistem %)
        out[c] = d
    by_run = []
    R, S = R_all, S_all
    for (c, run), g in R.groupby(["condition", "run"], sort=False):
        pend = g[~g.served]
        sr = S[(S.condition == c) & (S.run == run)]
        sv = g[g.served & g.verification_lag_s.notna()] if "verification_lag_s" in g else g.iloc[0:0]
        by_run.append({"run": int(run), "condition": c,
                       "first_response_p50": pct(g.first_response_ms).get("p50"),
                       "first_response_p99": pct(g.first_response_ms).get("p99"),
                       "urgent_ready_tepe_p50": pct(pend[pend.phase == "tepe"].urgent_ready_ms).get("p50"),
                       "urgent_ready_tepe_p95": pct(pend[pend.phase == "tepe"].urgent_ready_ms).get("p95"),
                       "urgent_treeshap_p50": pct(pend.urgent_treeshap_ms).get("p50"),
                       "valid": bool(g.valid.iloc[0]) if "valid" in g else None,
                       "other_cpu_mean": round(float(other_cpu(sr).mean()), 1),
                       "max_urgent_depth": int(sr.urgent_depth.max()),
                       "lateness_mean_ms": round(float(((g.sent_t - g.sched_t) * 1e3).clip(lower=0).mean()), 1),
                       "lateness_p95_ms": pct(((g.sent_t - g.sched_t) * 1e3).clip(lower=0)).get("p95"),
                       "verification_lag_p50": pct(sv.verification_lag_s).get("p50") if len(sv) else None})
    lock = {}
    for locked, g in L.groupby("locked"):
        lock["kilitli" if locked else "kilitsiz"] = {
            "trials": int(len(g)), "trials_with_duplicates": int((g.duplicates > 0).sum()),
            "duplicates_mean": round(float(g.duplicates.mean()), 1), "duplicates_max": int(g.duplicates.max()),
            "all_records_dispatched": bool(((g.unique == g.pending) & (g.left_pending == 0)).all()),
            "exactly_once": bool(((g.unique == g.pending) & (g.left_pending == 0) & (g.duplicates == 0)).all())}
    return {"by_condition": out, "by_run": by_run, "lock": lock}


def main(quick: bool = False, peak: int | None = None) -> dict:
    from app.tasks import redis_local, workers_local
    from benchmark.async_check import payloads_from_test
    from benchmark.report_style import step_dirs

    base = load_config()
    if not all(v["running"] for v in redis_local.status(base).values()):
        raise SystemExit("Redis çalışmıyor: python -m app.tasks.redis_local start")
    if any(w["alive"] for w in workers_local.status(base)):
        raise SystemExit("çalışan worker var; bu betik kendi worker'larını açar: python -m app.tasks.workers_local stop")
    profile = QUICK_PROFILE if quick else FULL_PROFILE
    if peak:                                          # adım 21: tepe hızı ortama göre ayarlanır, profilin biçimi aynı
        profile = [(k, s_, peak if k == "tepe" else r) for k, s_, r in profile]
    sched = schedule(profile)
    log.info("profil: %s → %d istek", profile, len(sched))
    rows = payloads_from_test(base, len(sched) + 300)
    payloads = [f for _, f in rows]
    vdir = base.path("workers_dir")
    vdir.mkdir(parents=True, exist_ok=True)

    from benchmark import measure_protocol
    parts, meta, run, ref_ts = [], [], 0, None
    try:
        for slot, ci in enumerate(ORDER):
            name, rate, thr = CONDITIONS[ci]
            for attempt in range(MAX_RETRIES + 1):
                log.info("koşum %d (sıra %d, deneme %d): %s başlıyor", run, slot, attempt, name)
                res = run_condition(name, rate, thr, base, payloads, sched, vdir, run)
                oc = float(other_cpu(res["snapshots"]).mean())
                gap = float(res["snapshots"].t.diff().max())      # sistem uykusu (adım 17: pil + 1 dk uyku ayarı)
                # adım 21 ek ölçütleri: istemci gecikmesi ve hız kayması (ortamın kendi geçici yavaşlaması)
                pc = measure_protocol.check(res["requests"].assign(served=res["requests"]["served"].astype(bool)),
                                            ref_ts, base.benchmark.protocol)
                valid = bool(oc <= BG_RUN_MAX and res["finished"] and gap <= MAX_SNAPSHOT_GAP_S and pc["valid"])
                for k in ("requests", "snapshots", "ticks"):
                    if len(res[k]):
                        res[k]["valid"] = valid
                parts.append(res)
                meta.append({"run": run, "slot": slot, "attempt": attempt, "condition": name, "verification_rate": rate,
                             "urgent_depth_threshold": res["threshold"], "load_seconds": round(res["load_seconds"], 2),
                             "all_finished": res["finished"], "processes": res["workers"], "idle_gate": res["idle_gate"],
                             "other_cpu_mean": round(oc, 1), "max_snapshot_gap_s": round(gap, 2), "valid": valid,
                             "protocol": pc})
                log.info("koşum %d: %s bitti (%.1f sn yük, tamamlandı: %s, dış CPU %%%.1f, istemci gecikmesi %.1f ms, "
                         "TreeSHAP kayması %s → %s)", run, name, res["load_seconds"], res["finished"], oc,
                         pc["peak_lateness_ms"], pc["treeshap_drift"], "geçerli" if valid else "GEÇERSİZ")
                run += 1
                if valid:
                    if ref_ts is None:
                        ref_ts = pc["peak_treeshap_ms"]
                    break
    finally:
        workers_local.stop(base)
    log.info("kilit deneyi")
    L = lock_experiment(base)

    R = pd.concat([p["requests"] for p in parts], ignore_index=True)
    S = pd.concat([p["snapshots"] for p in parts], ignore_index=True)
    T = pd.concat([p["ticks"] for p in parts if len(p["ticks"])], ignore_index=True)
    deadline = float(MEASURE["max_verification_delay_seconds"])
    summary = summarize(R, S, T, L, deadline)
    commit, dirty = git_info()
    report = {
        "conditions": {
            "machine": f"{platform.machine()} / {platform.system()} (Apple M1, 8 GB)", "date": time.strftime("%Y-%m-%d %H:%M"),
            "quick_profile": quick, "profile": [{"phase": k, "seconds": s, "rate_per_s": r} for k, s, r in profile],
            "n_requests_per_condition": int(len(sched)), "arrival": "deterministik, dilim içinde eşit aralıklı; tek istemci, süreç içi servis (HTTP yok)",
            "urgent_workers": URGENT_WORKERS, "verify_workers": VERIFY_WORKERS, "dispatch_worker": 1, "beat": 1,
            "dispatch_interval_seconds_measured": MEASURE["dispatch_interval_seconds"],
            "dispatch_interval_seconds_system": base.queues.dispatch_interval_seconds,
            "max_verification_delay_seconds_measured": MEASURE["max_verification_delay_seconds"],
            "max_verification_delay_seconds_system": base.queues.max_verification_delay_seconds,
            "urgent_depth_threshold_system": base.queues.urgent_depth_threshold,
            "verify_batch_size": base.queues.verify_batch_size, "verify_queue_max_batches": base.queues.verify_queue_max_batches,
            "dedup": False, "snapshot_seconds": SNAPSHOT_SECONDS,
            "lock_experiment": {"trials": LOCK_TRIALS, "dispatchers": LOCK_DISPATCHERS, "pending": LOCK_PENDING,
                                "send": "gerçek Celery gönderimi, dinlenmeyen atılabilir kuyruğa"},
            "run_order": [CONDITIONS[i][0] for i in ORDER],
            "background_control": {"cooldown_s": COOLDOWN_SECONDS, "idle_max_percent": BG_IDLE_MAX,
                                   "idle_seconds": BG_IDLE_SECONDS, "idle_wait_max_s": BG_WAIT_MAX,
                                   "run_other_cpu_max_percent": BG_RUN_MAX, "max_retries": MAX_RETRIES,
                                   "max_snapshot_gap_s": MAX_SNAPSHOT_GAP_S,
                                   "extra_criteria": base.benchmark.protocol.to_dict(),
                                   "sleep_prevention": "caffeinate -dimu (uyku engellendi)" if os.environ.get("FASTXAI_CAFFEINATED") else None,
                                   "n_cpu": os.cpu_count()},
            "model_version": None, "git_commit": commit, "git_uncommitted_changes": dirty,
            "runs": meta},
        **summary,
    }
    from app.models.xgboost_model import XGBModel, model_dir
    report["conditions"]["model_version"] = XGBModel.load(model_dir(base)).version
    if quick:                                        # deneme koşumu rapor verisinin üstüne YAZMAZ
        out_dir = base.path("artifacts_dir") / "reports" / "step17_quick"
        out_dir.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = step_dirs(STEP_SLUG)["data"]
    f = data_files(out_dir)
    R.to_csv(f["requests"], index=False)
    S.to_csv(f["snapshots"], index=False)
    T.to_csv(f["ticks"], index=False)
    L.to_csv(f["lock"], index=False)
    f["json"].write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(summary, indent=1, ensure_ascii=False, default=str))
    if not quick:
        from benchmark.generate_reports import step17
        step17()
    return report


def data_files(data_dir, overload: bool = False) -> dict:
    """Veri dosyalarının adları. overload=True: ilk ölçüm (aşırı yük senaryosu, step17_overload_*)."""
    pre = "step17_overload_" if overload else "step17_"
    return {"requests": data_dir / f"{pre}requests.csv.gz", "snapshots": data_dir / f"{pre}snapshots.csv",
            "ticks": data_dir / f"{pre}dispatch_ticks.csv", "lock": data_dir / f"{pre}lock_check.csv",
            "json": data_dir / ("step17_overload.json" if overload else "step17_dispatch.json")}


def resummarize(overload: bool = False) -> dict:
    """Ölçüm YAPMADAN, kayıtlı CSV'lerden özeti yeniden hesaplar (özet fonksiyonu düzeltildiğinde)."""
    from benchmark.report_style import step_dirs
    f = data_files(step_dirs(STEP_SLUG)["data"], overload)
    rep = json.loads(f["json"].read_text())
    R = pd.read_csv(f["requests"], low_memory=False)
    S = pd.read_csv(f["snapshots"])
    T = pd.read_csv(f["ticks"])
    L = pd.read_csv(f["lock"])
    rep.update(summarize(R, S, T, L, float(rep["conditions"]["max_verification_delay_seconds_measured"])))
    rep["conditions"]["summary_recomputed_at"] = time.strftime("%Y-%m-%d %H:%M")
    f["json"].write_text(json.dumps(rep, indent=2, ensure_ascii=False, default=str))
    return rep


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "resummarize":
        resummarize(overload="overload" in sys.argv[2:])
    else:
        pk = int(sys.argv[sys.argv.index("--peak") + 1]) if "--peak" in sys.argv else None
        main(quick=arg == "quick", peak=pk)
