"""Adım 15 — Yerel acil kuyruk worker'ları: N ayrı tek-süreçli Celery worker'ı (-P solo).

  .venv/bin/python -m app.tasks.workers_local start     # N = config.queues.urgent_workers
  .venv/bin/python -m app.tasks.workers_local status
  .venv/bin/python -m app.tasks.workers_local stop

Neden prefork değil: macOS'ta billiard alt süreçleri spawn ile açıyor ve Celery görevleri hata veriyor
(celery#9894). N ayrı süreç, Docker'daki "docker compose up --scale celery-worker=N" ile aynı model.
Önce iki Redis çalışmalı: python -m app.tasks.redis_local start
pid ve log dosyaları: config.paths.workers_dir (artifacts altında).
"""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from app.config import Config, load_config

CODE_DIR = Path(__file__).resolve().parents[2]


def worker_command(config: Config, i: int) -> list[str]:
    celery = Path(sys.executable).with_name("celery")
    return [str(celery), "-A", "app.tasks.celery_app", "worker",
            "-Q", config.queues.urgent_name, "-P", config.celery.worker_pool,
            "--prefetch-multiplier", str(config.celery.worker_prefetch_multiplier),
            "-n", f"urgent{i}@%h", "--loglevel=INFO", "--without-gossip", "--without-mingle"]


def _pidfiles(config: Config) -> list[Path]:
    d = config.path("workers_dir")
    return sorted(d.glob("urgent*.pid")) if d.exists() else []


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def status(config: Config) -> list[dict]:
    out = []
    for pf in _pidfiles(config):
        pid = int(pf.read_text())
        out.append({"name": pf.stem, "pid": pid, "alive": _alive(pid), "log": str(pf.with_suffix(".log"))})
    return out


def start(config: Config, n: int | None = None, wait_seconds: float = 30.0) -> list[dict]:
    n = n or config.queues.urgent_workers
    d = config.path("workers_dir")
    d.mkdir(parents=True, exist_ok=True)
    running = {s["name"] for s in status(config) if s["alive"]}
    for i in range(1, n + 1):
        name = f"urgent{i}"
        if name in running:
            continue
        log = open(d / f"{name}.log", "ab")
        p = subprocess.Popen(worker_command(config, i), cwd=CODE_DIR, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True)
        (d / f"{name}.pid").write_text(str(p.pid))
    # hazır olana kadar bekle (her worker modeli yükleyip "ready" yazar)
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        ready = [b"ready." in (d / f"urgent{i}.log").read_bytes() for i in range(1, n + 1)]
        if all(ready):
            break
        time.sleep(0.3)
    return status(config)


def stop(config: Config, timeout: float = 15.0) -> None:
    for pf in _pidfiles(config):
        pid = int(pf.read_text())
        if _alive(pid):
            os.kill(pid, signal.SIGTERM)                       # sıcak kapanış: elindeki görevi bitirir
            t = time.time() + timeout
            while _alive(pid) and time.time() < t:
                time.sleep(0.1)
            if _alive(pid):
                os.kill(pid, signal.SIGKILL)
        pf.unlink()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    cfg = load_config()
    if cmd == "start":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else None
        for s in start(cfg, n):
            print(s)
    elif cmd == "stop":
        stop(cfg)
        print("worker'lar durduruldu")
    elif cmd == "status":
        for s in status(cfg) or [{"durum": "çalışan worker yok"}]:
            print(s)
    else:
        sys.exit("kullanım: python -m app.tasks.workers_local start [N]|status|stop")
