"""Adım 15–17 — Yerel worker'lar: her havuz için ayrı tek-süreçli Celery worker'ları (-P solo) ve Beat.

  acil hat       (shap.urgent)  : config.queues.urgent_workers adet → urgent1..N
  doğrulama hattı (shap.verify)  : config.queues.verify_workers adet → verify1..M   (adım 16)
  sevkiyat       (shap.dispatch): 1 hafif worker → dispatch1, modeli yüklemez       (adım 17)
  Beat                          : 1 süreç → beat; periyodik sevkiyat görevini atar (adım 17)
  Havuzlar ayrı süreçlerdir: doğrulama yükü acil hattın worker'larını işgal etmez (spec §4.1). CPU ise
  bu makinede ORTAK; geri basınç bu yüzden var.

  .venv/bin/python -m app.tasks.workers_local start [N_acil] [M_dogrulama] [--no-dispatch]
      --no-dispatch: sevkiyat worker'ı ve Beat açılmaz (adım 16 ölçümü elle drain ile yeniden üretilirken)
  .venv/bin/python -m app.tasks.workers_local status
  .venv/bin/python -m app.tasks.workers_local stop
  python -m app.tasks.workers_local run <urgent|verify|dispatch|beat>
      Docker Compose (adım 21): TEK bir rolü ön planda çalıştırır (komut yereldekiyle aynı; config'ten kurulur).
      Konteyner başına bir süreç; acil hat "deploy.replicas" ile N kopya.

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


ROLES = ("urgent", "verify", "dispatch", "beat")


def worker_command(config: Config, role: str, i: int) -> list[str]:
    celery = Path(sys.executable).with_name("celery")
    if role == "beat":
        return [str(celery), "-A", "app.tasks.celery_app", "beat", "--loglevel=INFO",
                "--schedule", str(config.path("workers_dir") / config.celery.beat_schedule_file), "--pidfile="]
    queue = {"urgent": config.queues.urgent_name, "verify": config.queues.verify_name,
             "dispatch": config.queues.dispatch_name}[role]
    conc = []
    if config.celery.worker_pool != "solo":             # adım 22: Linux'ta prefork denemesi (tek konteyner, N süreç)
        conc = ["-c", os.environ.get("FASTXAI_WORKER_CONCURRENCY", "1")]
    return [str(celery), "-A", "app.tasks.celery_app", "worker",
            "-Q", queue, "-P", config.celery.worker_pool, *conc,
            "--prefetch-multiplier", str(config.celery.worker_prefetch_multiplier),
            "-n", f"{role}{i}@%h", "--loglevel=INFO", "--without-gossip", "--without-mingle"]


def _pidfiles(config: Config) -> list[Path]:
    d = config.path("workers_dir")
    return sorted(p for r in ROLES for p in d.glob(f"{r}*.pid")) if d.exists() else []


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


def _ready_marker(role: str) -> bytes:
    return b"beat: Starting" if role == "beat" else b"ready."


def start(config: Config, n: int | None = None, m: int | None = None, wait_seconds: float = 30.0,
          dispatcher: bool = True, extra_env: dict | None = None) -> list[dict]:
    """n acil + m doğrulama worker'ı (+ dispatcher ise sevkiyat worker'ı ve Beat) başlatır.

    Varsayılan sayılar config.queues'tan. Çalışanlar yeniden açılmaz. extra_env: alt süreçlere ek ortam
    değişkenleri (ör. ölçümde kısaltılmış süreli bir config için FASTXAI_CONFIG).
    """
    n = config.queues.urgent_workers if n is None else n
    m = config.queues.verify_workers if m is None else m
    d = config.path("workers_dir")
    d.mkdir(parents=True, exist_ok=True)
    running = {s["name"] for s in status(config) if s["alive"]}
    names = [("urgent", i) for i in range(1, n + 1)] + [("verify", i) for i in range(1, m + 1)]
    if dispatcher:
        names += [("dispatch", 1), ("beat", 1)]
    offsets = {}                                   # log ekleme modunda: yalnızca YENİ satırlarda "ready" ara
    for role, i in names:
        name = role if role == "beat" else f"{role}{i}"
        if name in running:
            offsets[name] = 0
            continue
        logfile = d / f"{name}.log"
        offsets[name] = logfile.stat().st_size if logfile.exists() else 0
        log = open(logfile, "ab")
        env = {**os.environ, **(extra_env or {})}
        if role == "dispatch":
            env["FASTXAI_WORKER_ROLE"] = "dispatch"          # model yüklenmez (celery_tasks._preload)
        p = subprocess.Popen(worker_command(config, role, i), cwd=CODE_DIR, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True, env=env)
        (d / f"{name}.pid").write_text(str(p.pid))
    # hazır olana kadar bekle (her worker modeli yükleyip "ready" yazar)
    deadline = time.time() + wait_seconds
    files = {(r, i): (r if r == "beat" else f"{r}{i}") for r, i in names}
    while time.time() < deadline:
        if all(_ready_marker(r) in (d / f"{files[r, i]}.log").read_bytes()[offsets[files[r, i]]:] for r, i in names):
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
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        n = int(args[0]) if len(args) > 0 else None
        m = int(args[1]) if len(args) > 1 else None
        for s in start(cfg, n, m, dispatcher="--no-dispatch" not in sys.argv):
            print(s)
    elif cmd == "stop":
        stop(cfg)
        print("worker'lar durduruldu")
    elif cmd == "run":                       # adım 21: Compose servisi — süreç bu rolün worker'ına dönüşür
        role = sys.argv[2] if len(sys.argv) > 2 else ""
        if role not in ROLES:
            sys.exit(f"rol: {ROLES}")
        if role == "dispatch":
            os.environ["FASTXAI_WORKER_ROLE"] = "dispatch"     # model yüklenmez (celery_tasks._preload)
        cfg.path("workers_dir").mkdir(parents=True, exist_ok=True)
        argv = worker_command(cfg, role, 1)
        os.chdir(CODE_DIR)
        os.execv(argv[0], argv)
    elif cmd == "status":
        for s in status(cfg) or [{"durum": "çalışan worker yok"}]:
            print(s)
    else:
        sys.exit("kullanım: python -m app.tasks.workers_local start [N_acil] [M_dogrulama] [--no-dispatch]|status|stop|run <rol>")
