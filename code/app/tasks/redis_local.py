"""Adım 15 — Yerel iki Redis süreci (adım 21'de Docker Compose servisleri bunun yerini alır).

  .venv/bin/python -m app.tasks.redis_local start    # broker (noeviction, AOF) + cache (allkeys-lru)
  .venv/bin/python -m app.tasks.redis_local status
  .venv/bin/python -m app.tasks.redis_local stop

Port, bellek sınırı ve tahliye politikası config.redis'ten okunur. Tahliye politikası sunucu geneli bir
ayar olduğu için iki ayrı SÜREÇ gerekir (spec §4.1); aynı sunucuda iki DB indeksi yetmez.
Veri/log dosyaları: config.paths.redis_dir (artifacts altında, git'e girmez).
"""
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

from app.config import Config, load_config
from app.tasks.result_store import broker_url, cache_url, redis_client

ROLES = ("broker", "cache")


def role_settings(config: Config, role: str) -> dict:
    r = config.redis
    url = broker_url(config) if role == "broker" else cache_url(config)
    u = urlparse(url)
    return {"url": url, "host": u.hostname, "port": u.port or 6379,
            "maxmemory_mb": getattr(r, f"{role}_maxmemory_mb"),
            "policy": getattr(r, f"{role}_maxmemory_policy"),
            "appendonly": getattr(r, f"{role}_appendonly")}


def server_args(s: dict, workdir) -> list[str]:
    return ["--port", str(s["port"]), "--bind", "127.0.0.1",
            "--maxmemory", f"{s['maxmemory_mb']}mb", "--maxmemory-policy", s["policy"],
            "--appendonly", "yes" if s["appendonly"] else "no", "--save", "",
            "--dir", str(workdir), "--logfile", str(workdir / "redis.log"),
            "--pidfile", str(workdir / "redis.pid"), "--daemonize", "yes"]


def ping(config: Config, url: str) -> bool:
    try:
        return bool(redis_client(url, config).ping())
    except Exception:
        return False


def start(config: Config) -> None:
    exe = shutil.which("redis-server")
    if exe is None:
        sys.exit("redis-server bulunamadı (macOS: brew install redis)")
    base = config.path("redis_dir")
    for role in ROLES:
        s = role_settings(config, role)
        if s["host"] not in ("localhost", "127.0.0.1"):
            sys.exit(f"{role}: {s['url']} yerel değil — bu betik yalnızca yerel çalışma içindir")
        if ping(config, s["url"]):
            print(f"{role}: zaten çalışıyor ({s['url']})")
            continue
        workdir = base / role
        workdir.mkdir(parents=True, exist_ok=True)
        subprocess.run([exe, *server_args(s, workdir)], check=True)
        for _ in range(50):
            if ping(config, s["url"]):
                break
            time.sleep(0.1)
        else:
            sys.exit(f"{role}: başlatılamadı, log: {workdir / 'redis.log'}")
        print(f"{role}: başlatıldı {s['url']} · maxmemory {s['maxmemory_mb']} MB · {s['policy']}"
              f" · AOF {'açık' if s['appendonly'] else 'kapalı'}")


def status(config: Config) -> dict:
    out = {}
    for role in ROLES:
        s = role_settings(config, role)
        if not ping(config, s["url"]):
            out[role] = {"url": s["url"], "running": False}
            continue
        c = redis_client(s["url"], config)
        mem = c.info("memory")
        out[role] = {"url": s["url"], "running": True, "policy": c.config_get("maxmemory-policy")["maxmemory-policy"],
                     "maxmemory_mb": int(mem["maxmemory"]) / 2**20, "used_mb": round(int(mem["used_memory"]) / 2**20, 2),
                     "keys": c.dbsize()}
    return out


def stop(config: Config) -> None:
    for role in ROLES:
        s = role_settings(config, role)
        if not ping(config, s["url"]):
            print(f"{role}: çalışmıyor")
            continue
        try:
            redis_client(s["url"], config).shutdown()
        except Exception:
            pass                                      # shutdown bağlantıyı kapatır; beklenen
        print(f"{role}: durduruldu")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    cfg = load_config()
    if cmd == "start":
        start(cfg)
    elif cmd == "stop":
        stop(cfg)
    elif cmd == "status":
        for role, st in status(cfg).items():
            print(role, st)
    else:
        sys.exit("kullanım: python -m app.tasks.redis_local start|status|stop")
