"""Adım 22 — Sistem düzeyi yük ölçümleri, Docker Compose üzerinde (HOST yöneticisi; K19, K23 #7, K27 #5–#7).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.system_compare run [grup ...]
    .venv/bin/python -m benchmark.system_compare status
    .venv/bin/python -m benchmark.system_compare build        # imaj fastxai:step22 (adım 22 kodu)
    .venv/bin/python -m benchmark.system_compare calibrate    # açık döngü profillerinin hızları (kapasite ölçümü)

Düzen (kullanıcı kararları K27):
  - Sistem (iki Redis, API, worker'lar, Beat) Compose ile, BÜTÜN konteynerleri aynı çekirdek kümesinde (cpuset; varsayılan
    "0-5" = 6 çekirdek) → üç sistemin toplam CPU'su aynı (K27 #7). S1'de API 5 uvicorn süreci (TreeSHAP yapabilen süreç
    sayısı S3'teki 4 acil + 1 doğrulama ile aynı); ayrıca S1 tek süreç referans kolu.
  - İstemci ayrı konteynerde, ayrı çekirdeklerde (cpuset "6-7"), 2 süreç; Compose ağı üzerinden HTTP (benchmark.run_tests).
  - Her koşumdan önce soğuma + boşta kapısı (host'ta VM dışı CPU; adım 17/21); koşum boyunca VM dışı CPU ortalaması ≤ sınır,
    uyku boşluğu yok; açık döngüde tepe döneminde istemci gecikmesi ≤ 10 ms; TreeSHAP süresi aynı koşulun ilk geçerli
    koşumuna göre ≤ %5 yavaş (adım 21 ölçütleri, benchmark.protocol). Geçersiz koşum bir kez tekrarlanır.
  - Koşul başına 3 tekrar, sistem sırası tekrarlar arasında döndürülür; her yığın açılışında ölçülmeyen bir ısınma koşumu.
  - Konteyner CPU/RAM: Docker Engine API stats akışı (1 sn).

Çıktılar: results/step22_karsilastirmalar/sistem/data/ (raw/<grup>/<koşul>/<tekrar>/ + özet CSV'ler).
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from app.config import load_config
from benchmark.report_style import REPO_ROOT, git_info

CODE = REPO_ROOT / "code"
PROJECT = "fastxai22"
IMAGE = "fastxai:step22"
SOCK = os.path.expanduser("~/.docker/run/docker.sock")
SYS_CPUSET, CLIENT_CPUSET = "0-5", "6-7"
STEP22 = "step22_karsilastirmalar"


def load_dir(config) -> Path:
    p = config.path("artifacts_dir") / "step22" / "load"
    p.mkdir(parents=True, exist_ok=True)
    return p


def out_root() -> Path:
    from benchmark.report_style import step_dirs
    return step_dirs(f"{STEP22}/sistem")["data"]


# ======================================================================== sistemler ve koşullar
LOAD_COMMON = {"redis.dedup_enabled": False}                 # tekrarlanan gövdeler dedup'a takılmasın (ölçüm)
SYSTEMS = {
    "S1": {"overrides": {"api.explain_mode": "sync", "api.result_store": "memory", "cache.enabled": False,
                         "api.warm_up_connections": False}, "api_workers": 5, "services": "s1",
           "label": "S1 senkron saf TreeSHAP (API 5 süreç)"},
    "S1tek": {"overrides": {"api.explain_mode": "sync", "api.result_store": "memory", "cache.enabled": False,
                            "api.warm_up_connections": False}, "api_workers": 1, "services": "s1",
              "label": "S1 tek süreç (referans)"},
    "S2": {"overrides": {"cache.enabled": False}, "api_workers": 1, "services": "all",
           "label": "S2 asenkron önbelleksiz"},
    "S3": {"overrides": {}, "api_workers": 1, "services": "all", "label": "S3 Fast-XAI"},
    # D3: kapalı döngüde tek API süreci (HTTP katmanı ~800 istek/sn) S2/S3'ün tavanını belirliyor; S1 5 süreçli → farkın
    # HTTP katmanından mı geldiğini ayırmak için ek kollar (aynı cpuset, API 4 süreç)
    "S2api4": {"overrides": {"cache.enabled": False}, "api_workers": 4, "services": "all",
               "label": "S2, API 4 süreç (ek kol)"},
    "S3api4": {"overrides": {}, "api_workers": 4, "services": "all", "label": "S3, API 4 süreç (ek kol)"},
}


def groups(config, calib: dict | None) -> dict:
    """Deney grupları: her koşul = (sistem, ek ayarlar, yük). calib: açık döngü hızları (calibrate çıktısı)."""
    G = {}
    c_levels = list(config.benchmark.concurrent_users)
    G["kapali_dongu"] = [{"cond": f"{s}_c{c}", "system": s, "load": {"kind": "closed", "users": c}}
                         for c in c_levels for s in ("S1", "S2", "S3", "S1tek", "S2api4", "S3api4")]
    if calib:
        for prof in ("tepe_alti", "tepe_ustu"):
            G.setdefault("tepe_profili", [])
            G["tepe_profili"] += [{"cond": f"{s}_{prof}", "system": s,
                                   "load": {"kind": "open", "profile": calib["profiles"][prof]}}
                                  for s in ("S1", "S2", "S3")]
        # D10: tepe profilinde de API 4 süreçli S2/S3 (kapalı döngüde darboğazın tek API süreci olduğu görüldü)
        G["tepe_profili_api4"] = [{"cond": f"{s}_{prof}", "system": s,
                                   "load": {"kind": "open", "profile": calib["profiles"][prof]}}
                                  for prof in ("tepe_alti", "tepe_ustu") for s in ("S2api4", "S3api4")]
        bp = []
        for cores, cpuset in (("2", "0-1"), ("4", "0-3")):
            prof = calib["backpressure_profiles"][cores]
            for name, ov in (("dogrulama_kapali", {"verification.verification_rate": 0.0}),
                             ("geri_basinc_acik", {}),
                             ("geri_basinc_kapali", {"queues.urgent_depth_threshold": 10**9})):
                bp.append({"cond": f"cpu{cores}_{name}", "system": "S3", "overrides": ov, "cpuset": cpuset,
                           "load": {"kind": "open", "profile": prof}})
            if cores == "2":
                for thr in (5, 100):
                    bp.append({"cond": f"cpu2_esik{thr}", "system": "S3", "cpuset": cpuset,
                               "overrides": {"queues.urgent_depth_threshold": thr},
                               "load": {"kind": "open", "profile": prof}})
        G["geri_basinc"] = bp
        prof = calib["profiles"]["tepe_ustu"]
        G["aof"] = [{"cond": f"aof_{a}", "system": "S3", "broker_aof": a == "acik", "fresh_stack_each_rep": True,
                     "load": {"kind": "open", "profile": prof}} for a in ("acik", "kapali")]
    G["worker_havuzu"] = [{"cond": f"S2_{pool}_c100", "system": "S2", "pool": pool,
                           "load": {"kind": "closed", "users": 100}} for pool in ("solo", "prefork")]
    return G


# ======================================================================== config ve compose override
def set_dotted(cfg, key, value):
    obj = cfg
    parts = key.split(".")
    for p in parts[:-1]:
        obj = getattr(obj, p)
    setattr(obj, parts[-1], value)


def write_sysconf(config, name: str, overrides: dict) -> str:
    cfg = copy.deepcopy(config)
    for k, v in {**LOAD_COMMON, **overrides}.items():
        set_dotted(cfg, k, v)
    data = cfg.to_dict()
    data.pop("config_dir", None)
    data["paths"] = {"dataset": "/work/dataset/application_train.csv", "artifacts_dir": "/work/code/artifacts",
                     "redis_dir": "/work/code/artifacts/redis", "workers_dir": "/work/code/artifacts/workers"}
    d = load_dir(config) / "sysconf"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.yaml").write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return f"/work/load/sysconf/{name}.yaml"


def write_override(config, conf_path: str, api_workers: int, cpuset: str, broker_aof: bool, pool: str,
                   broker_maxmemory: str = "512mb") -> Path:
    vol = [f"{load_dir(config)}:/work/load:ro"]
    env = {"FASTXAI_CONFIG": conf_path}
    app = {"image": IMAGE, "cpuset": cpuset, "environment": env, "volumes": vol}
    aof = "yes" if broker_aof else "no"
    svc = {
        "redis-broker": {"cpuset": cpuset, "command": f"redis-server --maxmemory {broker_maxmemory} --maxmemory-policy noeviction "
                                                      f"--appendonly {aof} --save \"\""},
        "redis-cache": {"cpuset": cpuset},
        "api": {**app, "command": ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000",
                                   "--workers", str(api_workers), "--log-level", "warning"]},
        "worker-urgent": {**app, "deploy": {"replicas": 4 if pool == "solo" else 1}},
        "worker-verify": dict(app), "worker-dispatch": dict(app), "beat": dict(app),
    }
    if pool == "prefork":
        svc["worker-urgent"]["environment"] = {**env, "FASTXAI_WORKER_CONCURRENCY": "4"}
    p = load_dir(config) / "compose.step22.yml"
    p.write_text(yaml.safe_dump({"services": svc}, sort_keys=False))
    return p


def compose(*args, check=True, capture=False):
    cmd = ["docker", "compose", "-p", PROJECT, "-f", str(CODE / "docker-compose.yml"),
           "-f", str(load_dir(load_config()) / "compose.step22.yml"), *args]
    r = subprocess.run(cmd, cwd=CODE, capture_output=capture, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"compose {' '.join(args)} başarısız: {r.stderr if capture else r.returncode}")
    return r


def wait_health(timeout=240) -> dict:
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen("http://localhost:8000/health", timeout=3) as f:
                return json.loads(f.read())
        except Exception:
            time.sleep(1.0)
    raise RuntimeError("API sağlıklı açılmadı")


def sysconf_name(system: str, cond_name: str) -> str:
    """Koşulun yapılandırma dosyası adı. Koşul adı alt klasör içerebilir (K30 tepe-vadi: "s1_alti/S1"); dosya adında
    "/" olmaz (D16)."""
    return f"{system}__{cond_name}".replace("/", "__")


def stack_up(config, system: str, cond: dict) -> dict:
    s = SYSTEMS[system]
    name = sysconf_name(system, cond["cond"])
    conf = write_sysconf(config, name, {**s["overrides"], **cond.get("overrides", {}),
                                        **({"celery.worker_pool": "prefork"} if cond.get("pool") == "prefork" else {})})
    write_override(config, conf, s["api_workers"], cond.get("cpuset", SYS_CPUSET), cond.get("broker_aof", True),
                   cond.get("pool", "solo"), cond.get("broker_maxmemory", "512mb"))
    compose("down", "--remove-orphans", check=False, capture=True)
    services = (["redis-broker", "redis-cache", "api"] if s["services"] == "s1" else [])
    compose("up", "-d", "--force-recreate", *services, capture=True)
    h = wait_health()
    time.sleep(6.0)                      # worker'lar modeli yüklesin (health yalnızca API'yi gösterir)
    return h


def container_ids() -> dict:
    r = subprocess.run(["docker", "ps", "--filter", f"label=com.docker.compose.project={PROJECT}",
                        "--format", "{{.ID}} {{.Names}}"], capture_output=True, text=True)
    return {n: i for i, n in (ln.split() for ln in r.stdout.strip().splitlines() if ln.strip())}


# ======================================================================== konteyner istatistikleri (Docker Engine API)
class DockerStats:
    def __init__(self, containers: dict):
        self.rows, self.procs, self.threads = [], [], []
        for name, cid in containers.items():
            p = subprocess.Popen(["curl", "-sN", "--unix-socket", SOCK,
                                  f"http://localhost/containers/{cid}/stats?stream=1"],
                                 stdout=subprocess.PIPE, text=True)
            th = threading.Thread(target=self._read, args=(name, p), daemon=True)
            th.start()
            self.procs.append(p)
            self.threads.append(th)

    def _read(self, name, p):
        for line in p.stdout:
            try:
                j = json.loads(line)
                cs, ms = j["cpu_stats"], j.get("memory_stats", {})
                self.rows.append({"t": time.time(), "container": name,
                                  "cpu_ns": cs["cpu_usage"]["total_usage"],
                                  "mem_mb": (ms.get("usage", 0) - (ms.get("stats", {}) or {}).get("inactive_file", 0)) / 2**20})
            except Exception:
                continue

    def stop(self) -> pd.DataFrame:
        for p in self.procs:
            p.terminate()
        for th in self.threads:
            th.join(timeout=2)
        return pd.DataFrame(self.rows)


# ======================================================================== host CPU (adım 17/21 protokolü)
def make_host_cpu(config):
    """docker_host.HostCpu + yöneticinin ALT süreçleri (istatistik akışı curl'leri, docker CLI) "bizim" sayılır; adım 21'de
    yönetici alt süreç açmıyordu, burada açıyor (ilk duman testinde dış CPU'yu %19,7'ye çıkardılar)."""
    import psutil
    from benchmark.docker_host import HostCpu

    class HostCpuTree(HostCpu):
        def _ours(self):
            super()._ours()
            try:
                for p in psutil.Process().children(recursive=True):
                    if p.pid not in self.procs:
                        self.procs[p.pid] = p
                        p.cpu_percent(None)
            except psutil.Error:
                pass

    return HostCpuTree(config.docker.vm_process_names)


# ======================================================================== bir koşum
def client_argv(config, run_dir_c: str, load: dict, verify_timeout: float, cpuset: str = CLIENT_CPUSET) -> list:
    commit, dirty = git_info()
    base = ["docker", "run", "--rm", "--name", f"{PROJECT}_client", "--network", f"{PROJECT}_default",
            "--cpuset-cpus", cpuset,
            "-v", f"{REPO_ROOT / 'dataset'}:/work/dataset:ro",
            "-v", f"{CODE / 'artifacts'}:/host_artifacts:ro",
            "-v", f"{load_dir(config)}:/work/load",
            "-v", f"{REPO_ROOT / 'results'}:/work/results",
            "-v", f"{CODE / 'benchmark'}:/work/code/benchmark:ro",      # ölçüm kodu host'tan (sistem kodu imajdan)
            "-e", "FASTXAI_BROKER_URL=redis://redis-broker:6379/0",
            "-e", "FASTXAI_CACHE_URL=redis://redis-cache:6379/0",
            "-e", f"FASTXAI_GIT_COMMIT={commit or ''}", IMAGE, "python", "-m", "benchmark.run_tests"]
    if load["kind"] == "closed":
        return base + ["closed", run_dir_c, "--users", str(load["users"]), "--duration", str(load.get("duration", 35)),
                       "--procs", "2", "--verify_timeout", str(verify_timeout)]
    return base + ["open", run_dir_c, "--profile", json.dumps(load["profile"]), "--procs", "2",
                   "--verify_timeout", str(verify_timeout)]


def run_dir(group: str, cond: str, rep: int, attempt: int) -> Path:
    return out_root() / "raw" / group / cond / f"rep{rep}_a{attempt}"


def treeshap_ref_ms(R: pd.DataFrame, load: dict) -> float | None:
    if load["kind"] == "open" and "phase" in R:
        R = R[R["phase"] == "tepe"]
    for col in ("urgent_treeshap_ms", "inline_treeshap_ms"):
        if col in R and R[col].notna().any():
            return float(R[col].dropna().mean())
    return None


def one_run(config, cpu, group: str, cond: dict, rep: int, refs: dict, warmup: bool = False) -> dict:
    from benchmark.docker_host import wait_idle
    d, prot = config.docker, config.benchmark.protocol
    load = cond["load"] if not warmup else {"kind": "closed", "users": 8, "duration": 10}
    # S2/S3: istemci acil kuyruk ve (S3) bekleyen doğrulamalar boşalana kadar bekler → sonraki koşuma iş taşmaz
    verify_timeout = 150.0 if SYSTEMS[cond["system"]]["services"] == "all" else 0.0
    attempts = []
    # yeniden koşumda önceki denemelerin klasörleri SİLİNMESİN (adım 22 denetimi): numara kaldığı yerden devam eder
    first = 0
    if not warmup:
        while run_dir(group, cond["cond"], rep, first).exists():
            first += 1
    for attempt in range(first, first + d.max_retries + 1):
        rd = run_dir(group, cond["cond"], rep, attempt) if not warmup else load_dir(config) / "warmup"
        if rd.exists():
            shutil.rmtree(rd)
        rd.mkdir(parents=True, exist_ok=True)
        gate = wait_idle(cpu, d) if not warmup else {"skipped": True}
        samples, stop = [], threading.Event()

        def sampler():
            cpu.sample()
            while not stop.is_set():
                time.sleep(d.host_sample_seconds)
                samples.append(cpu.sample())

        th = threading.Thread(target=sampler, daemon=True)
        th.start()
        stats = DockerStats(container_ids())
        rd_c = "/work/" + str(rd.relative_to(REPO_ROOT)) if not warmup else "/work/load/warmup"
        t0 = time.time()
        rc = subprocess.run(client_argv(config, rd_c, load, verify_timeout), capture_output=True, text=True)
        S = stats.stop()
        stop.set()
        th.join()
        if warmup:
            return {"warmup": True, "rc": rc.returncode, "stderr": rc.stderr[-500:]}
        H = pd.DataFrame(samples)
        S.to_csv(rd / "docker_stats.csv", index=False)
        H.to_csv(rd / "host_cpu.csv", index=False)
        cj = json.loads((rd / "client.json").read_text()) if (rd / "client.json").exists() else {}
        R = pd.read_csv(rd / "requests.csv.gz") if (rd / "requests.csv.gz").exists() else pd.DataFrame()
        # tepe/gönderim penceresi: host dış CPU yalnızca istemcinin gönderim süresinde değerlendirilir
        win = H[(H["t"] >= cj.get("t0", t0)) & (H["t"] <= cj.get("t_sent_end", time.time()))] if len(H) else H
        ext = win["external"].mean() if len(win) else 0.0
        gaps = np.diff(H["t"]).max() if len(H) > 1 else 0.0
        ok_bg = bool(ext <= d.bg_run_max and gaps <= d.host_sample_seconds + 2.0)
        late = None
        if load["kind"] == "open" and len(R) and "phase" in R:
            from benchmark.measure_protocol import peak_lateness_ms
            late = peak_lateness_ms(R)
        ok_late = late is None or late <= prot.lateness_max_ms
        ts = treeshap_ref_ms(R, load) if len(R) else None
        key = (group, cond["cond"])
        drift = None if (ts is None or key not in refs) else ts / refs[key] - 1.0
        ok_drift = drift is None or drift <= prot.treeshap_max_drift
        n_err = int((R["http"] != 200).sum()) if len(R) and "http" in R else None
        valid = bool(rc.returncode == 0 and ok_bg and ok_late and ok_drift and len(R) > 0)
        att = {"attempt": attempt, "rc": rc.returncode, "stderr_tail": rc.stderr[-400:], "gate": gate,
               "seconds": round(time.time() - t0, 1), "host_external_cpu_mean": round(float(ext), 2),
               "max_sample_gap_s": round(float(gaps), 2), "ok_background": ok_bg, "peak_lateness_ms": late,
               "ok_lateness": ok_late, "treeshap_ms": ts, "treeshap_ref_ms": refs.get(key), "treeshap_drift": drift,
               "ok_treeshap_drift": ok_drift, "n_requests": int(len(R)), "n_http_errors": n_err, "valid": valid}
        (rd / "run.json").write_text(json.dumps({"group": group, "cond": cond, "rep": rep, **att,
                                                 "client": cj}, indent=1, default=str))
        attempts.append(att)
        print(f"[{group}/{cond['cond']} r{rep} a{attempt}] rc={rc.returncode} n={len(R)} dış CPU %{ext:.1f} "
              f"gecikme {late} TreeSHAP {ts} kayma {drift} → {'GEÇERLİ' if valid else 'GEÇERSİZ'}", flush=True)
        if valid:
            if key not in refs and ts is not None:
                refs[key] = ts
            break
        if rc.returncode != 0:
            print(rc.stderr[-2000:], flush=True)
    return {"attempts": attempts, "valid": attempts[-1]["valid"]}


def status_file(config) -> Path:
    return load_dir(config) / "status.json"


def sequence(gname: str, conds: list, reps: int = 3) -> list:
    """(koşul, tekrar, yığın_aç, ısınma) sırası. Varsayılan: her tekrarda yığınlar (sistem / ayar) dönüşümlü sırada,
    yığın içindeki koşullar da dönüşümlü; her yığın açılışında bir ısınma koşumu. AOF grubu: her koşul için TAZE yığın,
    ısınmasız 3 ardışık koşum ("ilk doğrulamalı koşum" etkisi görünsün diye)."""
    seq = []
    if gname == "aof":
        for c in conds:
            for rep in range(reps):
                seq.append((c, rep, rep == 0, False))
        return seq
    stacks = {}
    for c in conds:
        stacks.setdefault(stack_key(c), []).append(c)
    keys = list(stacks)
    for rep in range(reps):
        k = rep % len(keys)
        for sk in keys[k:] + keys[:k]:
            cl = stacks[sk]
            j = rep % len(cl)
            for i, c in enumerate(cl[j:] + cl[:j]):
                seq.append((c, rep, i == 0, i == 0))
    return seq


def stack_key(c: dict) -> tuple:
    return (c["system"], json.dumps(c.get("overrides", {}), sort_keys=True), c.get("cpuset"), c.get("broker_aof", True),
            c.get("pool", "solo"))


def run_groups(config, names: list[str]):
    calib_f = load_dir(config) / "calibration.json"
    calib = json.loads(calib_f.read_text()) if calib_f.exists() else None
    G = groups(config, calib)
    st = json.loads(status_file(config).read_text()) if status_file(config).exists() else {"done": {}, "refs": {}}
    refs = {tuple(k.split("|")): v for k, v in st["refs"].items()}
    cpu = make_host_cpu(config)
    for gname in names or list(G):
        seq = sequence(gname, G[gname])
        need_stack = True
        for cond, rep, new_stack, warm in seq:
            tag = f"{gname}|{cond['cond']}|{rep}"
            if st["done"].get(tag) is True:
                need_stack = need_stack or new_stack
                continue
            if new_stack or need_stack:
                print(f"== yığın: {cond['system']} {cond['cond']} (tekrar {rep})", flush=True)
                stack_up(config, cond["system"], cond)
                if warm or (need_stack and gname != "aof"):
                    one_run(config, cpu, gname, cond, rep, refs, warmup=True)
                need_stack = False
            res = one_run(config, cpu, gname, cond, rep, refs)
            st["done"][tag] = res["valid"] or "invalid"
            st["refs"] = {"|".join(k): v for k, v in refs.items()}
            status_file(config).write_text(json.dumps(st, indent=1))
    compose("down", "--remove-orphans", check=False, capture=True)


# ======================================================================== kalibrasyon
def calibrate(config):
    """Açık döngü profillerinin hızları için kapasite ölçümü (S2 ve S3, kapalı döngü, c = 200; 6 çekirdek; ayrıca S3
    2 ve 4 çekirdek). Kural (verilenKararlarAdim22 D-yük): durgun = 0,2·C_acil; tepe_alti = 0,7·C_acil (S2 için kapasite
    altı); tepe_ustu = 1,3·C_acil (S2 tepede aşırı yüklü, S3 değil); ikisi de API tavanının %80'ini aşamaz. Geri basınç
    profilleri: acil hatta 1,10 × kapasite (adım 17 oranı) → tepe = 1,1·C_acil / (1 − sunulan oran)."""
    cpu = make_host_cpu(config)
    out = {}
    refs = {}
    for name, system, cpuset in (("S2_6", "S2", SYS_CPUSET), ("S3_6", "S3", SYS_CPUSET), ("S3_4", "S3", "0-3"),
                                 ("S3_2", "S3", "0-1"), ("S2_2", "S2", "0-1"), ("S2_4", "S2", "0-3")):
        cond = {"cond": f"kalibrasyon_{name}", "system": system, "cpuset": cpuset,
                "load": {"kind": "closed", "users": 200, "duration": 25}}
        stack_up(config, system, cond)
        one_run(config, cpu, "kalibrasyon", cond, 0, refs, warmup=True)
        one_run(config, cpu, "kalibrasyon", cond, 0, refs)
        R = pd.read_csv(run_dir("kalibrasyon", cond["cond"], 0, 0) / "requests.csv.gz")
        cj = json.loads((run_dir("kalibrasyon", cond["cond"], 0, 0) / "client.json").read_text())
        t0, t1 = cj["t0"] + 5, cj["t_sent_end"]
        w = R[(R["t_send"] >= t0) & (R["t_send"] <= t1)]
        pend = w[w["stage0"] == "pending"]
        out[name] = {"req_per_s": len(w) / (t1 - t0), "urgent_per_s": len(pend) / (t1 - t0),
                     "served_share": float((w["stage0"] == "preliminary").mean())}
        print(name, out[name], flush=True)
    compose("down", "--remove-orphans", check=False, capture=True)
    c_urg = out["S2_6"]["urgent_per_s"]
    api_cap = min(out["S3_6"]["req_per_s"], out["S2_6"]["req_per_s"] * 10)
    cap80 = 0.8 * api_cap
    low = round(0.2 * c_urg)
    alti, ustu = round(min(0.7 * c_urg, cap80)), round(min(1.3 * c_urg, cap80))
    prof = lambda peak, lo: [["isinma", lo, 5], ["durgun_1", lo, 15], ["tepe", peak, 15], ["durgun_2", lo, 30]]  # noqa
    bp = {}
    for cores in ("2", "4"):
        cu = out[f"S2_{cores}"]["urgent_per_s"]
        s = out[f"S3_{cores}"]["served_share"]
        peak = round(min(1.1 * cu / (1 - s), 0.8 * out[f"S3_{cores}"]["req_per_s"]))
        bp[cores] = prof(peak, round(0.2 * cu))
    from benchmark.ablation import conditions
    calib = {"conditions": conditions(config, {"image": IMAGE, "load": "kapalı döngü, 200 kullanıcı, 25 sn (ilk 5 sn hariç)",
                                               "rule": "verilenKararlarAdim22 D4, D9"}),
             "measured": out, "c_urgent_6": c_urg, "api_cap": api_cap,
             "profiles": {"tepe_alti": prof(alti, low), "tepe_ustu": prof(ustu, low)}, "backpressure_profiles": bp}
    (load_dir(config) / "calibration.json").write_text(json.dumps(calib, indent=1))
    (out_root() / "step22_calibration.json").write_text(json.dumps(calib, indent=1))
    print(json.dumps(calib, indent=1))
    return calib


def build_image():
    """fastxai:step21 üzerine yalnızca kod katmanı, kayıt defterine gitmeden (D2): konteynere kod kopyalanır, C++ modülü
    derlenir, docker commit. (docker/Dockerfile.step22 aynı işi BuildKit ile yapar ama kullanıcı yokken takılıyordu.)"""
    tmp = f"{PROJECT}_build"
    sh = lambda *a, **k: subprocess.run(list(a), check=True, **k)  # noqa: E731
    subprocess.run(["docker", "rm", "-f", tmp], capture_output=True)
    sh("docker", "run", "-d", "--name", tmp, "--entrypoint", "sleep", "fastxai:step21", "infinity", capture_output=True)
    ex = ["--exclude=" + e for e in (".venv", "artifacts", "core_cpp/build", "__pycache__", "*.pyc", "*.so",
                                     ".pytest_cache", ".DS_Store")]
    tar = subprocess.Popen(["tar", *ex, "-cf", "-", "."], cwd=CODE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    sh("docker", "exec", "-i", tmp, "sh", "-c", "cd /work/code && tar -xf - 2>/dev/null", stdin=tar.stdout)
    tar.wait()
    sh("docker", "exec", tmp, "sh", "-c", "cd /work/code && python -m app.core.build_cpp --clean >/tmp/b.log 2>&1 && "
       "python -c 'from app.core import _kdtree_cpp as m; print(m.compiler, m.build_flags)'")
    sh("docker", "stop", tmp, capture_output=True)
    sh("docker", "commit", "--change", 'ENTRYPOINT ["/work/code/docker/entrypoint.sh"]', "--change",
       'CMD ["sleep", "infinity"]', "--change", "WORKDIR /work/code", tmp, IMAGE, capture_output=True)
    subprocess.run(["docker", "rm", tmp], capture_output=True)
    return 0


if __name__ == "__main__":
    config = load_config()
    a = sys.argv[1:] or ["status"]
    if a[0] == "build":
        sys.exit(build_image())
    if a[0] == "payloads":
        sys.exit(subprocess.run(["docker", "run", "--rm", "-v", f"{REPO_ROOT / 'dataset'}:/work/dataset:ro",
                                 "-v", f"{CODE / 'artifacts'}:/host_artifacts:ro", "-v", f"{load_dir(config)}:/work/load",
                                 IMAGE, "python", "-m", "benchmark.run_tests", "payloads"]).returncode)
    if a[0] == "calibrate":
        calibrate(config)
    elif a[0] == "run":
        run_groups(config, a[1:])
    elif a[0] == "status":
        st = json.loads(status_file(config).read_text()) if status_file(config).exists() else {"done": {}}
        for k, v in st["done"].items():
            print(("✓ " if v is True else "✗ ") + k)
    elif a[0] == "down":
        compose("down", "--remove-orphans", check=False)
