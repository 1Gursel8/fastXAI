"""Adım 23 — Uçtan uca uzun koşum ve sınıra-yakınlık önceliği ölçümü, Docker Compose üzerinde (HOST yöneticisi; K28).

    .venv/bin/python -m benchmark.e2e_compare build          # imaj fastxai:step23 (fastxai:step21 + adım 23 kodu; D2 yolu)
    .venv/bin/python -m benchmark.e2e_compare payloads       # yük gövdeleri (adım 22'nin 20 bin test başvurusu)
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_compare calibrate
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_compare priority   # öncelik açık ↔ kapalı
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_compare e2e        # S3 → S2 → S1, 2'şer sa
    .venv/bin/python -m benchmark.e2e_compare status

Düzen adım 22 ile aynı (benchmark.system_compare'nin yığın, istatistik ve host CPU araçları): sistem cpuset 0–5, istemci
ayrı konteyner 6–7 (2 süreç), adım 17/21 protokolü. Adım 23 farkları (K27 #9, K28):
  - S2 ve S3 API 4 uvicorn süreci (S2api4 / S3api4), S1 5 süreç;
  - sonuç TTL'i ölçümde 20 dk (K28 #3) ve broker Redis'in bellek sınırı 1,5 GB (verilenKararlarAdim23);
  - istemci benchmark.e2e_run (satırları ve sunucu zaman damgalarını koşum boyunca toplar);
  - geçerlilik 30 sn'lik pencerelerle: VM dışı CPU > docker.bg_run_max ya da istemci gecikmesi >
    benchmark.protocol.lateness_max_ms olan pencere geçersiz; geçersiz pencere payı > %10 ise koşum bir kez yeniden
    (K28 #2). Kısa öncelik koşumlarında adım 22 kuralı (koşum ortalaması) + TreeSHAP kayması.

Ham veri git DIŞINDA: code/artifacts/step23/raw/<grup>/<koşul>/<tekrar>_a<deneme>/ (K28 #4); özetler ve görseller
results/step23_uctan_uca/ (benchmark.e2e_summary, benchmark.generate_reports step23).
"""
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

import benchmark.system_compare as sc
from app.config import load_config
from benchmark.report_style import REPO_ROOT, git_info

STEP23 = "step23_uctan_uca"
sc.IMAGE = "fastxai:step23"
sc.PROJECT = "fastxai23"
TTL_S = 1200                    # K28 #3
BROKER_MAXMEM = "512mb"         # Compose'un kendi değeri (verilenKararlarAdim23 D8: profil belleğe göre daraltıldı)
MEM_PROBE = {"group": "bellek_olcumu", "cond": "S3api4_400rps"}   # broker'da istek başına bayt ölçümü (D8)
RAW = "raw.noindex"             # ".noindex": macOS Spotlight bu klasörü dizinlemez (saniyelik eklenen dosyalar
                                # mds_stores'u sürekli tetikleyip host'ta dış CPU yükü yaratıyordu; verilenKararlarAdim23)
# D11: Masaüstü iCloud Drive'a eşitleniyor → ham veri ev klasöründe, iCloud ve Spotlight dışında (FASTXAI_RAW_ROOT ile
# değiştirilebilir). Kalibrasyonun ham verisi (adım 22 istemcisi) eskisi gibi artifacts/step23/raw.noindex altında.
RAW_ROOT = Path(os.environ.get("FASTXAI_RAW_ROOT", str(Path.home() / "fastxai_raw.noindex" / "step23")))
WINDOW_S = 30.0
MAX_BAD_WINDOWS = 0.10          # K28 #2
MIN_FREE_GB = 15.0              # K28 #5


def step23_dir(config) -> Path:
    p = config.path("artifacts_dir") / "step23"
    p.mkdir(parents=True, exist_ok=True)
    return p


def raw_root() -> Path:
    RAW_ROOT.mkdir(parents=True, exist_ok=True)
    return RAW_ROOT


def load_dir23(config) -> Path:
    p = step23_dir(config) / "load"
    p.mkdir(parents=True, exist_ok=True)
    return p


# adım 22 araçları adım 23 klasörlerine yönlensin (yığın config'i, compose override'ı, ısınma koşumu, kalibrasyon ham verisi)
sc.load_dir = load_dir23
sc.out_root = lambda: step23_dir(load_config())
sc.run_dir = lambda group, cond, rep, attempt: step23_dir(load_config()) / RAW / group / cond / f"rep{rep}_a{attempt}"


_sc_client_argv = sc.client_argv


def _client_argv_step23(config, run_dir_c, load, verify_timeout, cpuset=sc.CLIENT_CPUSET):
    """Adım 22 istemcisi (ısınma ve kalibrasyon koşumları) ham veriyi /work/code/artifacts/step23/… altına yazar:
    o klasör host'tan bağlanır (konteynerin kendi artifacts/ kopyası host'a yazmaz)."""
    argv = _sc_client_argv(config, run_dir_c, load, verify_timeout, cpuset)
    i = argv.index("--cpuset-cpus") + 2
    return argv[:i] + ["-v", f"{step23_dir(config)}:/work/code/artifacts/step23"] + argv[i:]


sc.client_argv = _client_argv_step23


def results_data(sub: str = "") -> Path:
    from benchmark.report_style import step_dirs
    return step_dirs(f"{STEP23}/{sub}" if sub else STEP23)["data"]


COMMON = {"redis.result_ttl_seconds": TTL_S}
E2E_SYSTEMS = ("S3api4", "S2api4", "S1")


# ======================================================================== yardımcılar
def free_gb() -> float:
    return shutil.disk_usage("/").free / 2**30


def ensure_disk(log):
    """K28 #5: host'ta boş alan < 15 GB ise yalnızca adsız kullanılmayan volume'lar ve derleme önbelleği silinir."""
    f = free_gb()
    if f >= MIN_FREE_GB:
        return {"free_gb": round(f, 1), "pruned": False}
    log(f"boş disk {f:.1f} GB < {MIN_FREE_GB} → docker volume prune (adsız) + builder prune")
    subprocess.run(["docker", "volume", "prune", "-f"], capture_output=True)
    subprocess.run(["docker", "builder", "prune", "-f"], capture_output=True)
    after = free_gb()
    if after < MIN_FREE_GB:
        # D14 #3 / D17: izin verilen temizlik yetmediyse ölçüm durur (imajlar ve variants volume'u korunur, K28 #5)
        log(f"DUR: temizlikten sonra boş disk {after:.1f} GB < {MIN_FREE_GB}")
        raise RuntimeError(f"boş disk {after:.1f} GB < {MIN_FREE_GB} GB (temizlikten sonra)")
    return {"free_gb_before": round(f, 1), "free_gb": round(after, 1), "pruned": True}


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(step23_dir(load_config()) / "e2e_compare.log", "a") as f:
        f.write(line + "\n")


def client_argv(config, rd: Path, profile: dict, collect_max_s: float, drain_max_s: float) -> list:
    commit, _ = git_info()
    rd_c = "/work/raw/" + str(rd.relative_to(raw_root()))
    return ["docker", "run", "--rm", "--name", f"{sc.PROJECT}_client", "--network", f"{sc.PROJECT}_default",
            "--cpuset-cpus", sc.CLIENT_CPUSET,
            "-v", f"{REPO_ROOT / 'dataset'}:/work/dataset:ro",
            "-v", f"{sc.CODE / 'artifacts'}:/host_artifacts:ro",
            "-v", f"{load_dir23(config)}:/work/load",
            "-v", f"{raw_root()}:/work/raw",
            "-v", f"{sc.CODE / 'benchmark'}:/work/code/benchmark:ro",
            "-e", "FASTXAI_BROKER_URL=redis://redis-broker:6379/0",
            "-e", "FASTXAI_CACHE_URL=redis://redis-cache:6379/0",
            "-e", f"FASTXAI_GIT_COMMIT={commit or ''}", sc.IMAGE, "python", "-m", "benchmark.e2e_run", rd_c,
            "--profile", json.dumps(profile), "--procs", "2", "--collect_max_s", str(collect_max_s),
            "--drain_max_s", str(drain_max_s)]


def read_requests(rd: Path) -> pd.DataFrame:
    parts = sorted(rd.glob("requests_p*.csv.gz"))
    if not parts:
        return pd.DataFrame()
    R = pd.concat([pd.read_csv(p, low_memory=False) for p in parts], ignore_index=True)
    if "top1_changed" in R:                       # True/False/boş → 1/0/NaN
        R["top1_changed"] = R["top1_changed"].map({True: 1.0, False: 0.0, "True": 1.0, "False": 0.0, 1: 1.0, 0: 0.0,
                                                   1.0: 1.0, 0.0: 0.0})
    return R


def windows_validity(R: pd.DataFrame, H: pd.DataFrame, t0: float, t_end: float, config) -> pd.DataFrame:
    """30 sn'lik pencere başına geçerlilik: VM dışı CPU ortalaması ve istemcinin zaman çizelgesinden gecikmesi."""
    edges = np.arange(t0, t_end + WINDOW_S, WINDOW_S)
    rows = []
    late = ((R["sent_t"] - R["sched_t"]) * 1e3).clip(lower=0) if len(R) else pd.Series(dtype=float)
    wR = np.digitize(R["sched_t"], edges) - 1 if len(R) else np.array([])
    wH = np.digitize(H["t"], edges) - 1 if len(H) else np.array([])
    for w in range(len(edges) - 1):
        ext = H.loc[wH == w, "external"].mean() if len(H) else np.nan
        lt = late[wR == w].mean() if len(R) else np.nan
        bad_cpu = bool(ext > config.docker.bg_run_max) if not np.isnan(ext) else False
        bad_late = bool(lt > config.benchmark.protocol.lateness_max_ms) if not np.isnan(lt) else False
        rows.append({"window": w, "t_start": edges[w], "external_cpu": ext, "lateness_ms": lt,
                     "bad_cpu": bad_cpu, "bad_lateness": bad_late, "valid": not (bad_cpu or bad_late)})
    return pd.DataFrame(rows)


def run_once(config, cpu, group: str, cond_name: str, system: str, overrides: dict, profile: dict, rep: int,
             collect_max_s: float, drain_max_s: float, idle_wait_s: float = 180.0) -> dict:
    """Bir koşum: yığın taze açılır (her koşum aynı başlangıç durumundan), ısınma, boşta kapısı, istemci."""
    d = config.docker
    first = 0
    while (raw_root() / group / cond_name / f"rep{rep}_a{first}").exists():
        first += 1                                       # adım 22 denetimi: önceki denemeler silinmez
    attempts = []
    for attempt in range(first, first + d.max_retries + 1):
        disk = ensure_disk(log)
        rd = raw_root() / group / cond_name / f"rep{rep}_a{attempt}"
        rd.mkdir(parents=True, exist_ok=True)
        cond = {"cond": cond_name, "system": system, "overrides": {**COMMON, **overrides},
                "broker_maxmemory": BROKER_MAXMEM}
        log(f"== {group}/{cond_name} r{rep} a{attempt}: yığın ({system})")
        health = sc.stack_up(config, system, cond)
        sc.one_run(config, cpu, group, cond, rep, {}, warmup=True)
        gate = _wait_idle(cpu, d, max_wait_s=idle_wait_s)
        log(f"   boşta kapısı: {gate}")
        samples, stop = [], threading.Event()

        def sampler():
            cpu.sample()
            while not stop.is_set():
                time.sleep(d.host_sample_seconds)
                samples.append(cpu.sample())

        th = threading.Thread(target=sampler, daemon=True)
        th.start()
        stats = sc.DockerStats(sc.container_ids())
        t0 = time.time()
        total = profile["n_cycles"] * sum(profile["cycle"])
        try:
            rc = subprocess.run(client_argv(config, rd, profile, collect_max_s, drain_max_s), capture_output=True,
                                text=True, timeout=total + drain_max_s + 900)
            rc_code, err = rc.returncode, rc.stderr[-1500:]
        except subprocess.TimeoutExpired as e:
            subprocess.run(["docker", "rm", "-f", f"{sc.PROJECT}_client"], capture_output=True)
            rc_code, err = -9, f"zaman aşımı: {e}"
        S = stats.stop()
        stop.set()
        th.join()
        S.to_csv(rd / "docker_stats.csv.gz", index=False)
        save_compose_logs(rd)
        H = pd.DataFrame(samples)
        H.to_csv(rd / "host_cpu.csv", index=False)
        cj = json.loads((rd / "client.json").read_text()) if (rd / "client.json").exists() else {}
        R = read_requests(rd)
        t_s, t_e = cj.get("t0", t0), cj.get("t_sent_end", time.time())
        W = windows_validity(R, H, t_s, t_e, config) if len(R) else pd.DataFrame()
        W.to_csv(rd / "windows_validity.csv", index=False)
        bad = float((~W["valid"]).mean()) if len(W) else 1.0
        gaps = float(np.diff(H["t"]).max()) if len(H) > 1 else 0.0
        ok_gap = gaps <= d.host_sample_seconds + 2.0
        n_err = int((R["http"] != 200).sum()) if len(R) else None
        valid = bool(rc_code == 0 and len(R) > 0 and bad <= MAX_BAD_WINDOWS and ok_gap)
        att = {"group": group, "cond": cond_name, "system": system, "overrides": cond["overrides"],
               "broker_maxmemory": BROKER_MAXMEM, "rep": rep, "attempt": attempt, "rc": rc_code, "stderr_tail": err,
               "gate": gate, "disk": disk, "health": {k: health.get(k) for k in ("model_version", "cache_enabled",
                                                                                   "margin_gate", "tree_size")},
               "seconds": round(time.time() - t0, 1), "n_requests": int(len(R)), "n_scheduled": cj.get("n_scheduled"),
               "n_http_errors": n_err, "n_retried": int(R["retried"].fillna(0).sum()) if len(R) else None,
               "bad_window_share": round(bad, 4), "n_windows": int(len(W)),
               "host_external_cpu_mean": round(float(H["external"].mean()), 2) if len(H) else None,
               "max_sample_gap_s": round(gaps, 2), "valid": valid, "client": cj,
               "image": sc.IMAGE, "git": git_info()}
        (rd / "run.json").write_text(json.dumps(att, indent=1, default=str))
        log(f"   bitti: rc={rc_code} n={len(R)} hata={n_err} geçersiz pencere %{bad * 100:.1f} → "
            f"{'GEÇERLİ' if valid else 'GEÇERSİZ'}")
        if rc_code != 0:
            log(err)
        attempts.append(att)
        if valid:
            break
    return {"attempts": attempts, "valid": attempts[-1]["valid"]}


def save_compose_logs(rd: Path) -> None:
    """Yığın kapanmadan önce bütün servislerin günlükleri (S2 takılması sonrası eklendi, verilenKararlarAdim23 D13):
    bir takılmanın nedeni sonradan aranabilsin. Zaman damgalı, sıkıştırılmış; hata olursa koşum yine kaydedilir."""
    import gzip
    try:
        r = sc.compose("logs", "--no-color", "--timestamps", check=False, capture=True)
        with gzip.open(rd / "compose_logs.txt.gz", "wt") as f:
            f.write(r.stdout or "")
            f.write(r.stderr or "")
    except Exception as e:                                   # günlük kaydı ölçümü düşürmesin
        log(f"   günlükler kaydedilemedi: {e}")


def rerun(config, system: str, rep: int):
    """Bir sistemin uzun koşumunun ek tekrarı (kullanıcı kararı, adım 23: S2'nin 3. döngüsündeki takılma sonrası).
    Önceki tekrarlar silinmez; aynı profil, aynı ayarlar."""
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    prof, cal = calib(config)["e2e_profile"], calib(config)
    tag = f"e2e|{system}|{rep}"
    if st["done"].get(tag) is True:
        log(f"{tag} zaten geçerli; atlandı")
        return
    ov = {"api.result_store_max_items": cal["s1_result_store_max_items"]} if system == "S1" else {}
    res = run_once(config, cpu, "e2e", system, system, ov, prof, rep, collect_max_s=1100, drain_max_s=900,
                   idle_wait_s=1800)
    st["done"][tag] = res["valid"] or "invalid"
    save_status(config, st)
    sc.compose("down", "--remove-orphans", check=False, capture=True)


def _wait_idle(cpu, d, max_wait_s: float = 180.0, quiet_s: float = 30.0):
    """Adım 17/21 kapısının uzun koşum hâli (verilenKararlarAdim23 D5): soğuma, sonra VM dışı CPU art arda quiet_s
    boyunca docker.bg_idle_max'ın altında olana kadar en çok max_wait_s beklenir. Sağlanamazsa koşum yine başlar
    (geçerliliği pencere kuralı belirler) ve bekleme kayda geçer."""
    time.sleep(d.cooldown_seconds)
    t0, ok_since, last = time.time(), None, []
    cpu.sample()
    while time.time() - t0 < max_wait_s:
        time.sleep(1.0)
        s = cpu.sample()
        last = (last + [s["external"]])[-60:]
        if s["external"] <= d.bg_idle_max:
            ok_since = ok_since or time.time()
            if time.time() - ok_since >= quiet_s:
                return {"waited_s": round(time.time() - t0, 1), "idle": True}
        else:
            ok_since = None
    return {"waited_s": round(time.time() - t0, 1), "idle": False, "external_last60_mean": round(float(np.mean(last)), 1)}


def status_path(config) -> Path:
    return step23_dir(config) / "status.json"


def load_status(config) -> dict:
    p = status_path(config)
    return json.loads(p.read_text()) if p.exists() else {"done": {}}


def save_status(config, st: dict):
    status_path(config).write_text(json.dumps(st, indent=1))


# ======================================================================== kalibrasyon (D4 kuralı, API 4 süreç)
def calibrate(config) -> dict:
    """C = S2api4'ün kapalı döngü iş hızı (200 kullanıcı, 25 sn, ilk 5 sn hariç); API tavanı = S3api4'ünki."""
    cpu = sc.make_host_cpu(config)
    out = {}
    for name, system in (("S2api4", "S2api4"), ("S3api4", "S3api4")):
        cond = {"cond": f"kalibrasyon_{name}", "system": system, "overrides": COMMON, "broker_maxmemory": BROKER_MAXMEM,
                "load": {"kind": "closed", "users": 200, "duration": 25}}
        sc.stack_up(config, system, cond)
        sc.one_run(config, cpu, "kalibrasyon", cond, 0, {}, warmup=True)
        res = sc.one_run(config, cpu, "kalibrasyon", cond, 0, {})
        a = res["attempts"][-1]["attempt"]
        rd = sc.run_dir("kalibrasyon", cond["cond"], 0, a)
        R = pd.read_csv(rd / "requests.csv.gz")
        cj = json.loads((rd / "client.json").read_text())
        t0, t1 = cj["t0"] + 5, cj["t_sent_end"]
        w = R[(R["t_send"] >= t0) & (R["t_send"] <= t1)]
        out[name] = {"req_per_s": len(w) / (t1 - t0), "served_share": float((w["stage0"] == "preliminary").mean()),
                     "valid": res["valid"], "attempt": a}
        log(f"kalibrasyon {name}: {out[name]}")
    sc.compose("down", "--remove-orphans", check=False, capture=True)
    C = out["S2api4"]["req_per_s"]
    api_cap = out["S3api4"]["req_per_s"]
    prof, mem = memory_bounded_profile(config, C, api_cap)
    from benchmark.ablation import conditions
    calib = {"conditions": conditions(config, {"image": sc.IMAGE, "load": "kapalı döngü, 200 kullanıcı, 25 sn (ilk 5 sn hariç)",
                                               "rule": "K28 #1: durgun 0,15·C, tepe 1,2·C (API tavanının %80'iyle sınırlı)"}),
             "measured": out, "C": C, "api_cap": api_cap, "memory": mem,
             "e2e_profile": prof,
             "priority_profile": {"cycle": [60, prof["cycle"][1], 330], "n_cycles": 1, "low": prof["low"],
                                  "peak": prof["peak"]},
             "s1_result_store_max_items": int(round(mem["mean_rate"] * TTL_S / 5))}
    (load_dir23(config) / "calibration.json").write_text(json.dumps(calib, indent=1))
    (results_data("") / "step23_calibration.json").write_text(json.dumps(calib, indent=1))
    log(json.dumps({k: calib[k] for k in ("C", "api_cap", "e2e_profile", "priority_profile")}))
    return calib


def memory_bounded_profile(config, C: float, api_cap: float) -> tuple[dict, dict]:
    """verilenKararlarAdim23 D8. K28 #1'in profili (24 dk durgun 0,15C + 6 dk tepe → 1,2C) 20 dk TTL ile broker'da en
    yoğun 20 dakikada ~266 bin kayıt (~950 MB) tutuyor; 4 GB'lık VM'e sığmıyor. Kural: tepe 1,2C (API tavanının %80'iyle
    sınırlı) ve döngü 30 dk korunur; durgun 0,05C'ye iner; tepe süresi, herhangi bir 20 dk penceredeki kayıtlar × ölçülen
    bayt/kayıt ≤ broker sınırının %80'i (spec §4.1 uyarı eşiği, redis.broker_memory_warn_ratio) olacak kadar (30 sn'lik
    adımlarla, en çok 6 dk)."""
    import pandas as pd
    rd = raw_root() / MEM_PROBE["group"] / MEM_PROBE["cond"] / "rep0_a0"
    s = pd.read_csv(rd / "snapshots.csv")
    end = s.dropna(subset=["broker_used_mb"]).iloc[-1]
    n = json.loads((rd / "run.json").read_text())["n_requests"]
    bpr = (float(end["broker_used_mb"]) - float(s["broker_used_mb"].dropna().iloc[0])) * 2**20 / n
    budget_mb = config.redis.broker_memory_warn_ratio * int(BROKER_MAXMEM.rstrip("mb"))
    max_records = budget_mb * 2**20 / bpr
    low, peak = round(0.05 * C), round(min(1.2 * C, 0.8 * api_cap))
    w = 360
    while w > 30 and low * (TTL_S - w) + w * (low + peak) / 2 > max_records:
        w -= 30
    L = 1800
    pre = (L - w) // 2
    prof = {"cycle": [pre, w, L - w - pre], "n_cycles": 4, "low": low, "peak": peak}
    mean = (low * (L - w) + w * (low + peak) / 2) / L
    mem = {"bytes_per_request": round(bpr, 1), "probe_requests": n, "probe_broker_used_mb_end": float(end["broker_used_mb"]),
           "probe_vm_memavailable_mb_min": float(s["vm_memavailable_mb"].min()),
           "budget_mb": budget_mb, "max_records_in_ttl": int(max_records),
           "worst_ttl_window_records": int(low * (TTL_S - w) + w * (low + peak) / 2), "mean_rate": round(mean, 1),
           "k28_profile_worst_window_records": int(round(0.15 * C)) * (TTL_S - 360) + 360 * (round(0.15 * C) + peak) // 2}
    return prof, mem


def calib(config) -> dict:
    return json.loads((load_dir23(config) / "calibration.json").read_text())


# ======================================================================== öncelik ölçümü (K27 #10)
def priority(config, reps: int = 3):
    """S3api4, kısa tepe-vadi profili; öncelik açık ↔ kapalı, sıra tekrarlar arasında dönüşümlü."""
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    prof = calib(config)["priority_profile"]
    conds = [("oncelik_acik", {"verification.prioritize_near_boundary": True}),
             ("oncelik_kapali", {"verification.prioritize_near_boundary": False})]
    for rep in range(reps):
        order = conds if rep % 2 == 0 else conds[::-1]
        for name, ov in order:
            tag = f"oncelik|{name}|{rep}"
            if st["done"].get(tag) is True:
                continue
            res = run_once(config, cpu, "oncelik", name, "S3api4", ov, prof, rep, collect_max_s=1100, drain_max_s=600,
                           idle_wait_s=600)
            st["done"][tag] = res["valid"] or "invalid"
            save_status(config, st)
    sc.compose("down", "--remove-orphans", check=False, capture=True)


# ======================================================================== uzun koşum (spec §7.3)
def e2e(config):
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    prof = calib(config)["e2e_profile"]
    cal = calib(config)
    for system in E2E_SYSTEMS:
        tag = f"e2e|{system}|0"
        if st["done"].get(tag) is True:
            continue
        # D9: S1'in süreç içi sonuç deposu, S2/S3'ün 20 dk TTL'ine denk pencereyle sınırlı (5 süreç)
        ov = {"api.result_store_max_items": cal["s1_result_store_max_items"]} if system == "S1" else {}
        res = run_once(config, cpu, "e2e", system, system, ov, prof, 0, collect_max_s=1100, drain_max_s=900,
                       idle_wait_s=1800)
        st["done"][tag] = res["valid"] or "invalid"
        save_status(config, st)
        sc.compose("down", "--remove-orphans", check=False, capture=True)


def payloads(config):
    src = sc.CODE / "artifacts" / "step22" / "load" / "payloads_test_20000.jsonl"
    dst = load_dir23(config) / src.name
    if not dst.exists():
        shutil.copy(src, dst)
    print(dst, sum(1 for _ in open(dst)))


if __name__ == "__main__":
    config = load_config()
    a = sys.argv[1:] or ["status"]
    if a[0] == "build":
        sys.exit(sc.build_image())
    elif a[0] == "payloads":
        payloads(config)
    elif a[0] == "calibrate":
        calibrate(config)
    elif a[0] == "priority":
        priority(config)
    elif a[0] == "e2e":
        e2e(config)
    elif a[0] == "rerun":                                    # rerun S2api4 1
        rerun(config, a[1], int(a[2]))
    elif a[0] == "all":
        calibrate(config)
        priority(config)
        e2e(config)
    elif a[0] == "status":
        for k, v in load_status(config)["done"].items():
            print(("✓ " if v is True else "✗ ") + k)
    elif a[0] == "down":
        sc.compose("down", "--remove-orphans", check=False)
