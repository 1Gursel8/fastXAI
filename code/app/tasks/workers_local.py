"""Adım 15–16 — Yerel worker'lar: her havuz için ayrı tek-süreçli Celery worker'ları (-P solo).

  acil hat       (shap.urgent): config.queues.urgent_workers adet → urgent1..N
  doğrulama hattı (shap.verify): config.queues.verify_workers adet → verify1..M   (adım 16)
  Havuzlar ayrı süreçlerdir: doğrulama yükü acil hattın worker'larını işgal etmez (spec §4.1).

  .venv/bin/python -m app.tasks.workers_local start [N_acil] [M_dogrulama]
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


def worker_command(config: Config, role: str, i: int) -> list[str]:
    celery = Path(sys.executable).with_name("celery")
    queue = config.queues.urgent_name if role == "urgent" else config.queues.verify_name
    return [str(celery), "-A", "app.tasks.celery_app", "worker",
            "-Q", queue, "-P", config.celery.worker_pool,
            "--prefetch-multiplier", str(config.celery.worker_prefetch_multiplier),
            "-n", f"{role}{i}@%h", "--loglevel=INFO", "--without-gossip", "--without-mingle"]


def _pidfiles(config: Config) -> list[Path]:
    d = config.path("workers_dir")
    return sorted(list(d.glob("urgent*.pid")) + list(d.glob("verify*.pid"))) if d.exists() else []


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


def start(config: Config, n: int | None = None, m: int | None = None, wait_seconds: float = 30.0) -> list[dict]:
    """n acil + m doğrulama worker'ı başlatır (varsayılan: config.queues). Çalışanlar yeniden açılmaz."""
    n = config.queues.urgent_workers if n is None else n
    m = config.queues.verify_workers if m is None else m
    d = config.path("workers_dir")
    d.mkdir(parents=True, exist_ok=True)
    running = {s["name"] for s in status(config) if s["alive"]}
    names = [("urgent", i) for i in range(1, n + 1)] + [("verify", i) for i in range(1, m + 1)]
    offsets = {}                                   # log ekleme modunda: yalnızca YENİ satırlarda "ready" ara
    for role, i in names:
        name = f"{role}{i}"
        if name in running:
            offsets[name] = 0
            continue
        logfile = d / f"{name}.log"
        offsets[name] = logfile.stat().st_size if logfile.exists() else 0
        log = open(logfile, "ab")
        p = subprocess.Popen(worker_command(config, role, i), cwd=CODE_DIR, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True)
        (d / f"{name}.pid").write_text(str(p.pid))
    # hazır olana kadar bekle (her worker modeli yükleyip "ready" yazar)
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        if all(b"ready." in (d / f"{r}{i}.log").read_bytes()[offsets[f"{r}{i}"]:] for r, i in names):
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
        m = int(sys.argv[3]) if len(sys.argv) > 3 else None
        for s in start(cfg, n, m):
            print(s)
    elif cmd == "stop":
        stop(cfg)
        print("worker'lar durduruldu")
    elif cmd == "status":
        for s in status(cfg) or [{"durum": "çalışan worker yok"}]:
            print(s)
    else:
        sys.exit("kullanım: python -m app.tasks.workers_local start [N_acil] [M_dogrulama]|status|stop")
