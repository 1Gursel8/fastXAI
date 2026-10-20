"""Adım 15 — Celery worker havuzlarının karşılaştırması (K18 kararının ölçümü, tekrarlanabilir hâli).

İlk ölçüm adım 15'te geçici bir betikle yapılmıştı; rapor görselleri yalnızca kayıtlı veriden üretildiği
için burada yeniden ve kalıcı olarak ölçülür.

Yöntem: her yapılandırma için worker(lar) açılır, N görev (gerçek test başvuruları, gerçek TreeSHAP)
kuyruğa atılır, kuyruğun boşalma süresi ölçülür (gönderim dahil). prefork macOS'ta çalışmadığı için
(billiard spawn, celery#9894) ölçülemez; yalnızca görev hatası sayısı kaydedilir.

Önce: python -m app.tasks.redis_local start   (çalışan worker OLMAMALI)
Çalıştırma: .venv/bin/python -m benchmark.worker_pool_check
Çıktı: results/step15_asenkron_mimari/data/step15_worker_pools.json
"""
import json
import logging
import os
import platform
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import numpy as np

from app.config import load_config

log = logging.getLogger(__name__)
CODE_DIR = Path(__file__).resolve().parents[1]

CONFIGS = [
    {"label": "prefork, 4 alt süreç", "args": ["-P", "prefork", "-c", "4"], "n": 50, "procs": 1},
    {"label": "threads, 4 iş parçacığı, prefetch 1", "args": ["-P", "threads", "-c", "4", "--prefetch-multiplier", "1"], "n": 400, "procs": 1},
    {"label": "threads, 4 iş parçacığı, prefetch 4", "args": ["-P", "threads", "-c", "4", "--prefetch-multiplier", "4"], "n": 400, "procs": 1},
    {"label": "solo, 1 süreç", "args": ["-P", "solo", "--prefetch-multiplier", "1"], "n": 1000, "procs": 1},
    {"label": "solo, 4 ayrı süreç (seçilen)", "args": ["-P", "solo", "--prefetch-multiplier", "1"], "n": 4000, "procs": 4},
]


def start_workers(cfg, args, procs, logdir):
    celery = Path(sys.executable).with_name("celery")
    ps = []
    for i in range(procs):
        log_f = open(logdir / f"pool_{i}.log", "wb")
        ps.append(subprocess.Popen([str(celery), "-A", "app.tasks.celery_app", "worker", "-Q", cfg.queues.urgent_name,
                                    *args, "-n", f"pool{i}@%h", "--without-gossip", "--without-mingle",
                                    "--loglevel=INFO"], cwd=CODE_DIR, stdout=log_f, stderr=subprocess.STDOUT,
                                   start_new_session=True))
    deadline = time.time() + 40
    while time.time() < deadline:
        if all(b"ready." in (logdir / f"pool_{i}.log").read_bytes() for i in range(procs)):
            break
        time.sleep(0.3)
    time.sleep(2.0)                                         # prefork/spawn alt süreçleri modeli yüklesin
    return ps


def stop_workers(ps):
    for p in ps:
        os.killpg(p.pid, signal.SIGTERM)
    for p in ps:
        try:
            p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)


def main(timeout_s: float = 45.0) -> dict:
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks import redis_local, workers_local
    from app.tasks.celery_app import URGENT_TASK, make_celery
    from app.tasks.result_store import RedisResultStore
    from app.tasks.serialization import shap_message
    from benchmark.report_style import step_dirs

    cfg = load_config()
    if not all(v["running"] for v in redis_local.status(cfg).values()):
        raise SystemExit("Redis çalışmıyor: python -m app.tasks.redis_local start")
    if any(w["alive"] for w in workers_local.status(cfg)):
        raise SystemExit("çalışan worker var; önce: python -m app.tasks.workers_local stop")
    m, _, _ = build_model_matrices(cfg)
    X = m["test"][1].to_numpy(np.float32)
    ver = XGBModel.load(model_dir(cfg)).version
    cel = make_celery(cfg)
    store = RedisResultStore.from_config(cfg)
    logdir = cfg.path("workers_dir")
    logdir.mkdir(parents=True, exist_ok=True)
    out = []
    for c in CONFIGS:
        store.r.delete(cfg.queues.urgent_name)
        ps = start_workers(cfg, c["args"], c["procs"], logdir)
        n = c["n"]
        rids = [str(uuid.uuid4()) for _ in range(n)]
        for r in rids:
            store.put(r, {"bench": True})
        t0 = time.time()
        for r, x in zip(rids, X[:n]):
            cel.send_task(URGENT_TASK, args=[shap_message(r, x, ver, "accept", time.time())], queue=cfg.queues.urgent_name)
        t_send = time.time() - t0
        pending = set(rids)
        deadline = t0 + timeout_s
        while pending and time.time() < deadline:
            pending = {r for r in pending if (store.get(r) or {}).get("final") is None}
            time.sleep(0.05)
        t_end = time.time()
        logs = b"".join((logdir / f"pool_{i}.log").read_bytes() for i in range(c["procs"]))
        errors = logs.count(b"raised unexpected") + logs.count(b"Task handler raised error")
        done = n - len(pending)
        stop_workers(ps)
        for r in rids:
            store.r.delete(store.key(r))
        store.r.delete(cfg.queues.urgent_name)
        row = {"label": c["label"], "args": " ".join(c["args"]), "processes": c["procs"], "n_tasks": n,
               "completed": done, "task_errors": errors, "send_seconds": round(t_send, 3),
               "elapsed_seconds": round(t_end - t0, 3), "timed_out": bool(pending),
               "throughput_per_s": round(done / (t_end - t0), 1) if done else 0.0}
        log.info("%s", row)
        out.append(row)
    rep = {"conditions": {"machine": f"{platform.machine()} / {platform.system()} (Apple M1, 8 GB)",
                          "timeout_seconds": timeout_s, "model_version": ver,
                          "method": "N gerçek test başvurusu acil kuyruğa; boşalma süresi gönderim dahil"},
           "pools": out}
    path = step_dirs("step15_asenkron_mimari")["data"] / "step15_worker_pools.json"
    path.write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    return rep


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(main(), indent=2, ensure_ascii=False))
