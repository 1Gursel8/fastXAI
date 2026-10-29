"""Adım 24 — Arayüzün HOST çalıştırıcısı (K29, K32): Canlı yığını, arayüz konteyneri ve yük senaryosu.

    .venv/bin/python -m benchmark.site_host build      # imaj fastxai:step24 (fastxai:step21 + bugünkü kod; adım 22 D2 yolu)
    .venv/bin/python -m benchmark.site_host up         # Canlı yığını (S3 + istek başına sistem) + arayüz (localhost:8501)
    .venv/bin/python -m benchmark.site_host serve      # çalıştırıcı (127.0.0.1:8610); arayüz senaryoyu buradan başlatır
    .venv/bin/python -m benchmark.site_host scenario s1_alti    # senaryoyu arayüzsüz koş (aynı kod)
    .venv/bin/python -m benchmark.site_host down       # hepsini kapat

Düzen:
  - Canlı yığını (K29 E): S3api4 yapılandırması (API 4 süreç, 4 acil + 1 doğrulama worker'ı, sevkiyat, Beat; adım 23 ile
    aynı) + `api.allow_system_override: true` → istekte `system` = S1 / S2 / S3. Sistem cpuset 0–5.
  - Arayüz ayrı Compose projesinde (`fastxai24ui`, docker-compose.ui.yml, cpuset 6–7): yığın değişse de açık kalır; API'ye
    ve çalıştırıcıya host.docker.internal üzerinden ulaşır.
  - Yük senaryosu (K32 #1, #2, #5): Canlı yığını kapanır; S3 → S2 → S1 her biri KENDİ yığınıyla (adım 23 yapılandırmaları:
    S1 5 API süreci, S2/S3 4) ve aynı kısa tepe-vadi profiliyle (aynı gövdeler, aynı zamanlama) koşulur; istemci ayrı
    konteynerde (6–7, adım 23 istemcisi). Her sistemden sonra kuyruklar boşalana kadar beklenir. Bitince Canlı yığını
    geri açılır. Bu bir GÖSTERİMDİR (tek koşum, boşta kapısı kısa); asıl ölçümler adım 22–23.

Ham veri: ~/fastxai_raw.noindex/step24/senaryo/<zaman>/<sistem>/ (arayüz salt okunur bağlar); özetler aynı klasörde
(`summary.json`, `seconds.csv`).
"""
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pandas as pd

import benchmark.e2e_compare as ec
import benchmark.e2e_load as el
import benchmark.system_compare as sc
from app.config import load_config
from benchmark.report_style import git_info

sc.IMAGE = "fastxai:step24"
ec.RAW_ROOT = Path(os.environ.get("FASTXAI_RAW24", str(Path.home() / "fastxai_raw.noindex" / "step24")))
UI_PROJECT = "fastxai24ui"
HOST_PORT = 8610
DEMO_SYSTEM = "S3api4"
ORDER = ("S3api4", "S2api4", "S1")
LABEL = {"S1": "S1 senkron saf TreeSHAP", "S2api4": "S2 asenkron önbelleksiz", "S3api4": "S3 Fast-XAI"}
DEMO_OVERRIDES = {"api.allow_system_override": True}
# Senaryo profili (D2): adım 23'ün tepeleri (S1 altı 840, S1 üstü 1.380/sn; K30 #5) ve düz tepesi (40 sn), kısaltılmış
# durgun dönemlerle: 30 sn durgun → 70 sn tepe (15 sn yükseliş + 40 sn düz + 15 sn iniş) → 90 sn vadi = 190 sn.
SCENARIO_CYCLE = [30, 70, 90]


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] [site] {msg}"
    print(line, flush=True)
    p = step24_dir(load_config()) / "site_host.log"
    with open(p, "a") as f:
        f.write(line + "\n")


def step24_dir(config) -> Path:
    p = config.path("artifacts_dir") / "step24"
    p.mkdir(parents=True, exist_ok=True)
    return p


def scenario_profiles(config) -> dict:
    """K32 #2: iki profil. Tepeler ve düz tepe adım 23'ün kayıtlı planından (k30_plan.json); yoksa adım 23 değerleri."""
    peaks, low, ramp, plateau = {"s1_alti": 840, "s1_ustu": 1380}, 40, 15, 40
    p = el.plan_path(config)
    if p.exists():
        pl = json.loads(p.read_text())
        peaks = {k: int(v) for k, v in pl["peaks"].items()}
        sp = pl["short_profiles"]["s1_alti"]
        low, ramp = int(sp["low"]), int(sp.get("ramp", ramp))
    cyc = list(SCENARIO_CYCLE)
    cyc[1] = 2 * ramp + plateau
    return {name: {"cycle": cyc, "n_cycles": 1, "low": low, "peak": peak, "shape": "plateau", "ramp": ramp}
            for name, peak in peaks.items()}


# ======================================================================== yığınlar
def demo_up(config) -> dict:
    """Canlı yığını: S3api4 + istek başına sistem seçimi (adım 23 ayarları: TTL 20 dk, broker 512 MB, dedup kapalı)."""
    cond = {"cond": "site_canli", "system": DEMO_SYSTEM, "overrides": {**ec.COMMON, **DEMO_OVERRIDES},
            "broker_maxmemory": ec.BROKER_MAXMEM}
    h = sc.stack_up(config, DEMO_SYSTEM, cond)
    log(f"Canlı yığını açık (model {h.get('model_version')})")
    return h


def ui_compose(*args, check=True):
    env = {**os.environ, "FASTXAI_RAW24": str(ec.raw_root())}
    cmd = ["docker", "compose", "-p", UI_PROJECT, "-f", str(sc.CODE / "docker-compose.ui.yml"), *args]
    r = subprocess.run(cmd, cwd=sc.CODE, capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"ui compose {' '.join(args)}: {r.stderr[-800:]}")
    return r


def ui_up():
    (ec.raw_root() / "senaryo").mkdir(parents=True, exist_ok=True)
    step24_dir(load_config())
    ui_compose("up", "-d", "--force-recreate")
    log("arayüz açık: http://localhost:8501")


# ======================================================================== senaryo
class Scenario:
    """Tek seferde bir senaryo; durum çalıştırıcının /status ucunda."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {"running": False, "phase": "idle", "history": []}

    def status(self) -> dict:
        with self.lock:
            return json.loads(json.dumps(self.state, default=str))

    def _set(self, **kw):
        with self.lock:
            self.state.update(kw)

    def start(self, config, profile_name: str) -> dict:
        profs = scenario_profiles(config)
        if profile_name not in profs:
            return {"ok": False, "error": f"bilinmeyen profil: {profile_name}"}
        with self.lock:
            if self.state["running"]:
                return {"ok": False, "error": "bir senaryo zaten sürüyor"}
            self.state.update({"running": True, "phase": "başlıyor", "profile": profile_name,
                               "profile_def": profs[profile_name], "started_at": time.time(), "systems": {},
                               "current": None, "error": None})
        threading.Thread(target=self._run, args=(config, profile_name, profs[profile_name]), daemon=True).start()
        return {"ok": True}

    def _run(self, config, name: str, prof: dict):
        ts = time.strftime("%Y%m%d_%H%M%S")
        root = ec.raw_root() / "senaryo" / f"{ts}_{name}"
        self._set(dir=str(root.relative_to(ec.raw_root())))
        cpu = sc.make_host_cpu(config)
        try:
            for system in ORDER:
                rd = root / system
                self._set(current=system, phase=f"{LABEL[system]}: yığın açılıyor")
                log(f"senaryo {name}: {system} yığını")
                el.fresh_stack(config, cpu, system, f"site_{name}")
                self._set(phase=f"{LABEL[system]}: yük gönderiliyor", current_dir=str(rd.relative_to(ec.raw_root())),
                          current_started=time.time())
                att = el.measure(config, cpu, rd, prof, {"group": "site_senaryo", "profile": name, "system": system},
                                 warm_s=0, collect_max_s=400, drain_max_s=420)
                self._set(phase=f"{LABEL[system]}: kuyruklar boşalıyor")
                dr = el.wait_drained(config, 420)
                summ = summarize_run(config, rd, system, prof)
                summ.update({"drain": dr, "valid_protocol": att.get("valid"), "n_http_errors": att.get("n_http_errors")})
                (rd / "summary.json").write_text(json.dumps(summ, indent=1, default=float))
                with self.lock:
                    self.state["systems"][system] = summ
                sc.compose("down", "--remove-orphans", check=False, capture=True)
            self._set(phase="Canlı yığını geri açılıyor", current=None)
            demo_up(config)
            self._set(phase="bitti")
            log(f"senaryo {name} bitti: {root}")
        except Exception as e:                                     # senaryo yarıda kalsa da Canlı geri açılır
            log(f"senaryo hatası: {e}")
            self._set(phase="hata", error=str(e))
            try:
                demo_up(config)
            except Exception as e2:
                self._set(error=f"{e}; Canlı yığını açılamadı: {e2}")
        finally:
            with self.lock:
                self.state["running"] = False
                self.state["history"].append({"dir": self.state.get("dir"), "profile": name,
                                              "phase": self.state["phase"], "finished_at": time.time()})


def summarize_run(config, rd: Path, system: str, prof: dict) -> dict:
    """Bir sistemin senaryo koşumunun özeti (adım 23'ün özet işlevleriyle) + saniyelik seri (seconds.csv)."""
    from benchmark.e2e_summary import band, cycles, docker_seconds, enrich, per_second, system_summary
    from benchmark.k30_summary import _load, recovery
    run, cj, S, H, snaps, _ = _load(rd)
    thr, delta, _ = band(config)
    R = enrich(ec.read_requests(rd), cj["t0"], thr, delta, procs=int(cj.get("procs", 2)))
    D = docker_seconds(S, cj["t0"])
    sec = per_second(R, snaps, D, H, cj["t0"])
    sec = sec[sec["sec"] >= 0]
    sec.to_csv(rd / "seconds.csv", index=False, float_format="%.4f")
    C = cycles(R, sec, sum(prof["cycle"]))
    sm = system_summary(system, R, sec, C, run, prof)
    ok = R["http"] == 200
    for col, nm in (("first_ms", "first"), ("ready_ms", "ready"), ("own_ms", "own")):
        v = R.loc[ok, col].dropna()
        for p in (50, 95, 99):
            sm[f"{nm}_all_p{p}"] = float(np.percentile(v, p)) if len(v) else None
    pend = R[R["pending"] & ok] if "pending" in R else R.iloc[:0]
    sm["urgent_treeshap_ms_mean"] = float(pend["urgent_treeshap_ms"].mean()) if len(pend) else None
    sm["urgent_queue_wait_p95_ms"] = float(np.percentile(pend["urgent_queue_wait_ms"].dropna(), 95)) \
        if len(pend) and pend["urgent_queue_wait_ms"].notna().any() else None
    sm["n_timeouts"] = int((R["http"] == -2).sum())
    sm["recovery"] = recovery(sec, prof)
    sm.update({"label": LABEL[system], "profile": prof, "git": git_info()[0]})
    return sm


SCENARIO = Scenario()


def export(config) -> list:
    """Raporlanacak arayüz verisini results/step24_site/data/'ya kopyalar: oturum kaydı ve her profilin son senaryosu."""
    import shutil
    from benchmark.report_style import RESULTS_DIR
    out = RESULTS_DIR / "step24_site" / "data"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    sess = step24_dir(config) / "step24_ui_session.csv"
    if sess.exists():
        shutil.copy(sess, out / sess.name)
        paths.append(out / sess.name)
    root = ec.raw_root() / "senaryo"
    for prof in ("s1_alti", "s1_ustu"):
        runs = sorted(p for p in root.glob(f"*_{prof}") if all((p / s / "summary.json").exists() for s in ORDER))
        if not runs:
            continue
        last = runs[-1]
        dst = out / f"senaryo_{prof}"
        dst.mkdir(exist_ok=True)
        (dst / "KAYNAK.txt").write_text(f"{last.name}\n")
        for s in ORDER:
            for fn in ("summary.json", "seconds.csv"):
                shutil.copy(last / s / fn, dst / f"{s}_{fn}")
                paths.append(dst / f"{s}_{fn}")
    return paths


# ======================================================================== çalıştırıcı (HTTP)
class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, obj: dict):
        body = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/status"):
            return self._json(200, {**SCENARIO.status(), "profiles": scenario_profiles(load_config())})
        return self._json(404, {"error": "yok"})

    def do_POST(self):
        if self.path.startswith("/scenario/"):
            return self._json(200, SCENARIO.start(load_config(), self.path.rsplit("/", 1)[1]))
        return self._json(404, {"error": "yok"})

    def log_message(self, *a):
        pass


def serve(port: int = HOST_PORT, bind: str = "127.0.0.1"):
    srv = ThreadingHTTPServer((bind, port), Handler)
    log(f"çalıştırıcı dinliyor: {bind}:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    config = load_config()
    a = sys.argv[1:] or ["status"]
    if a[0] == "build":
        sys.exit(sc.build_image())
    elif a[0] == "up":
        demo_up(config)
        ui_up()
    elif a[0] == "ui":
        ui_up()
    elif a[0] == "serve":
        serve(bind=a[1] if len(a) > 1 else "127.0.0.1")
    elif a[0] == "scenario":
        SCENARIO.start(config, a[1])
        while SCENARIO.status()["running"]:
            time.sleep(5)
        print(json.dumps(SCENARIO.status(), indent=1, default=str)[:3000])
    elif a[0] == "export":
        print(export(config))
    elif a[0] == "down":
        ui_compose("down", check=False)
        sc.compose("down", "--remove-orphans", check=False, capture=True)
    elif a[0] == "status":
        print(json.dumps(scenario_profiles(config), indent=1))
