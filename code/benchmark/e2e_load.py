"""Adım 23 — yük ölçümleri yeni kurallarla (K30, kullanıcı kararı): kapasite kalibrasyonu, yük taraması, tepe-vadi,
dayanıklılık. HOST yöneticisi; düzen ve araçlar benchmark.e2e_compare / system_compare ile aynı (sistem cpuset 0–5,
istemci ayrı konteyner 6–7, adım 17/21/23 protokolü, ham veri iCloud dışında).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_load calibrate   # C1, C2, C3 + istemci tavanı
    .venv/bin/python -m benchmark.e2e_load plan        # ızgara ve profiller (karşılaştırma ölçümünden ÖNCE kayda geçer)
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_load sweep       # yük taraması
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_load peaks       # tepe-vadi (S1 altı / üstü)
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_load endurance   # S1 üstü, 2 sa
    .venv/bin/python -m benchmark.e2e_load all | status

Adalet kuralı (K30 #1): yük adımları ve profiller MUTLAK hızlardır; üç sisteme aynı gövdeler, aynı sıra, aynı zamanlama.
C1/C2/C3 yalnızca ızgarayı seçmek ve kapasiteyi raporlamak için ölçülür. Izgara `plan` ile kalibrasyondan hemen sonra
yazılır; sonraki komutlar yalnızca kayıtlı planı okur (sonuca göre ızgara seçilemez).
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd

import benchmark.e2e_compare as ec
import benchmark.system_compare as sc
from app.config import load_config
from benchmark.report_style import REPO_ROOT, git_info

SYSTEMS = ("S1", "S2api4", "S3api4")
ORDERS = (("S1", "S2api4", "S3api4"), ("S3api4", "S2api4", "S1"), ("S2api4", "S3api4", "S1"))   # K30 #1
BROKER_MAXMEM_MB = int(ec.BROKER_MAXMEM.rstrip("mb"))
CALIB_DIR = "k30_kalibrasyon.nosync"   # adım 22 istemcisinin ham verisi repo içinde kalmak zorunda (bağlama yolu);
                                        # ".nosync": iCloud eşitlemez (D11; kısa koşumlar, dosyalar bir kez yazılır)


def k(config):
    return config.benchmark.k30


def log(msg: str):
    ec.log(f"[K30] {msg}")


def plan_path(config) -> Path:
    return ec.load_dir23(config) / "k30_plan.json"


def calib_path(config) -> Path:
    return ec.load_dir23(config) / "k30_calibration.json"


def status_path(config) -> Path:
    return ec.step23_dir(config) / "status_k30.json"


def load_status(config) -> dict:
    p = status_path(config)
    return json.loads(p.read_text()) if p.exists() else {"done": {}}


def save_status(config, st: dict):
    status_path(config).write_text(json.dumps(st, indent=1))


def s1_overrides(config) -> dict:
    """D9: S1'in süreç içi sonuç deposu sınırlı. İstemci S1'de kayda geri dönmediği için yalnızca belleği korur."""
    return {"api.result_store_max_items": 18600}


def overrides_for(config, system: str) -> dict:
    return s1_overrides(config) if system == "S1" else {}


# ======================================================================== istemci
def client_argv(config, rd: Path, profile: dict, collect_max_s: float, drain_max_s: float, procs: int = 2) -> list:
    """e2e_compare.client_argv + süreç sayısı + istek zaman aşımı (K30 #8) + yüksek dosya tanıtıcısı sınırı (aşırı
    yükte binlerce açık bağlantı)."""
    commit, _ = git_info()
    rd_c = "/work/raw/" + str(rd.relative_to(ec.raw_root()))
    return ["docker", "run", "--rm", "--name", f"{sc.PROJECT}_client", "--network", f"{sc.PROJECT}_default",
            "--cpuset-cpus", sc.CLIENT_CPUSET, "--ulimit", "nofile=65536:65536",
            "-v", f"{REPO_ROOT / 'dataset'}:/work/dataset:ro",
            "-v", f"{sc.CODE / 'artifacts'}:/host_artifacts:ro",
            "-v", f"{ec.load_dir23(config)}:/work/load",
            "-v", f"{ec.raw_root()}:/work/raw",
            "-v", f"{sc.CODE / 'benchmark'}:/work/code/benchmark:ro",
            "-e", "FASTXAI_BROKER_URL=redis://redis-broker:6379/0",
            "-e", "FASTXAI_CACHE_URL=redis://redis-cache:6379/0",
            "-e", f"FASTXAI_GIT_COMMIT={commit or ''}", sc.IMAGE, "python", "-m", "benchmark.e2e_run", rd_c,
            "--profile", json.dumps(profile), "--procs", str(procs), "--collect_max_s", str(collect_max_s),
            "--drain_max_s", str(drain_max_s), "--request_timeout", str(k(config).request_timeout_s)]


def _procs(config) -> int:
    return int(json.loads(calib_path(config).read_text())["client"]["procs"]) if calib_path(config).exists() else 2


def _patched_run_once_client(config):
    """e2e_compare.run_once istemciyi modül düzeyindeki client_argv ile çağırır → K30 istemcisine yönlendir."""
    procs = _procs(config)
    ec.client_argv = lambda cfg, rd, prof, cm, dm: client_argv(cfg, rd, prof, cm, dm, procs)


# ======================================================================== broker araçları
def broker(*cmd) -> str:
    r = sc.compose("exec", "-T", "redis-broker", *cmd, check=False, capture=True)
    return (r.stdout or "").strip()


def backlog(config) -> dict:
    from app.tasks.verification import pending_keys
    out = {"urgent": int(broker("redis-cli", "LLEN", config.queues.urgent_name) or 0),
           "verify": int(broker("redis-cli", "LLEN", config.queues.verify_name) or 0)}
    out["pending"] = sum(int(broker("redis-cli", "ZCARD", key) or 0) for key in pending_keys(config))
    return out


def wait_drained(config, max_s: float) -> dict:
    t0 = time.time()
    while True:
        b = backlog(config)
        if not any(b.values()) or time.time() - t0 > max_s:
            return {**b, "waited_s": round(time.time() - t0, 1), "drained": not any(b.values())}
        time.sleep(2.0)


def flush_results(config) -> str:
    """Adımlar arasında sonuç deposu temizlenir (K30 #3): yalnızca sonuç kayıtları; Celery'nin kuyruk ve bağlama
    anahtarlarına dokunulmaz (FLUSHDB yönlendirmeyi bozardı)."""
    pre = config.redis.result_key_prefix
    broker("sh", "-c", f"redis-cli --scan --pattern '{pre}*' | xargs -r -n 500 redis-cli DEL > /dev/null")
    return broker("redis-cli", "INFO", "memory").split("used_memory_human:")[-1].split()[0]


# ======================================================================== tek ölçüm (yığın açıkken)
def measure(config, cpu, rd: Path, profile: dict, meta: dict, warm_s: float, collect_max_s: float,
            drain_max_s: float, procs: int | None = None) -> dict:
    """İstemciyi koştur, konteyner ve host CPU'sunu örnekle, pencere geçerliliğini (ısınma sonrası) yaz."""
    from benchmark.e2e_run import profile_total
    d = config.docker
    rd.mkdir(parents=True, exist_ok=True)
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
    try:
        rc = subprocess.run(client_argv(config, rd, profile, collect_max_s, drain_max_s, procs or _procs(config)),
                            capture_output=True, text=True, timeout=profile_total(profile) + drain_max_s + 900)
        rc_code, err = rc.returncode, rc.stderr[-1500:]
    except subprocess.TimeoutExpired as e:
        subprocess.run(["docker", "rm", "-f", f"{sc.PROJECT}_client"], capture_output=True)
        rc_code, err = -9, f"zaman aşımı: {e}"
    S = stats.stop()
    stop.set()
    th.join()
    S.to_csv(rd / "docker_stats.csv.gz", index=False)
    H = pd.DataFrame(samples)
    H.to_csv(rd / "host_cpu.csv", index=False)
    cj = json.loads((rd / "client.json").read_text()) if (rd / "client.json").exists() else {}
    R = ec.read_requests(rd)
    t_s, t_e = cj.get("t0", t0) + warm_s, cj.get("t_sent_end", time.time())
    W = ec.windows_validity(R, H, t_s, t_e, config) if len(R) else pd.DataFrame()
    W.to_csv(rd / "windows_validity.csv", index=False)
    bad = float((~W["valid"]).mean()) if len(W) else 1.0
    gaps = float(np.diff(H["t"]).max()) if len(H) > 1 else 0.0
    valid = bool(rc_code == 0 and len(R) > 0 and bad <= ec.MAX_BAD_WINDOWS and gaps <= d.host_sample_seconds + 2.0)
    att = {**meta, "rc": rc_code, "stderr_tail": err, "seconds": round(time.time() - t0, 1), "n_requests": int(len(R)),
           "n_scheduled": cj.get("n_scheduled"),
           "n_http_errors": int((R["http"] != 200).sum()) if len(R) else None,
           "n_timeouts": int((R["http"] == -2).sum()) if len(R) else None,
           "n_retried": int(R["retried"].fillna(0).sum()) if len(R) else None,
           "bad_window_share": round(bad, 4), "n_windows": int(len(W)),
           "host_external_cpu_mean": round(float(H["external"].mean()), 2) if len(H) else None,
           "max_sample_gap_s": round(gaps, 2), "valid": valid, "client": cj, "image": sc.IMAGE, "git": git_info()}
    (rd / "run.json").write_text(json.dumps(att, indent=1, default=str))
    return att


def fresh_stack(config, cpu, system: str, cond_name: str, extra: dict | None = None) -> dict:
    cond = {"cond": cond_name, "system": system, "overrides": {**ec.COMMON, **overrides_for(config, system),
                                                                **(extra or {})},
            "broker_maxmemory": ec.BROKER_MAXMEM}
    health = sc.stack_up(config, system, cond)
    sc.one_run(config, cpu, "k30_isinma", cond, 0, {}, warmup=True)
    return {"cond": cond, "health": {kk: health.get(kk) for kk in ("model_version", "cache_enabled", "margin_gate")}}


# ======================================================================== 1) kalibrasyon (K30 #2)
def calibrate(config) -> dict:
    kk = k(config)
    cpu = sc.make_host_cpu(config)
    sc.run_dir = lambda group, cond, rep, attempt: (ec.step23_dir(load_config()) / CALIB_DIR / group / cond /
                                                    f"rep{rep}_a{attempt}")
    prev = json.loads(calib_path(config).read_text()) if calib_path(config).exists() else {}
    cap = prev.get("capacity", {})
    for rep in range(kk.reps):
        for system in ORDERS[rep % len(ORDERS)]:
            key = f"{system}|{rep}"
            if key in cap:
                continue
            cond = {"cond": f"kapasite_{system}", "system": system,
                    "overrides": {**ec.COMMON, **overrides_for(config, system)}, "broker_maxmemory": ec.BROKER_MAXMEM,
                    "load": {"kind": "closed", "users": kk.calib_users, "duration": kk.calib_duration_s}}
            ec.ensure_disk(log)
            sc.stack_up(config, system, cond)
            sc.one_run(config, cpu, "kapasite", cond, rep, {}, warmup=True)
            res = sc.one_run(config, cpu, "kapasite", cond, rep, {})
            a = res["attempts"][-1]["attempt"]
            rd = sc.run_dir("kapasite", cond["cond"], rep, a)
            R = pd.read_csv(rd / "requests.csv.gz")
            cj = json.loads((rd / "client.json").read_text())
            t0, t1 = cj["t0"] + kk.calib_skip_s, cj["t_sent_end"]
            w = R[(R["t_send"] >= t0) & (R["t_send"] <= t1)]
            cap[key] = {"system": system, "rep": rep, "req_per_s": len(w) / (t1 - t0),
                        "served_share": float((w["stage0"] == "preliminary").mean()), "valid": res["valid"],
                        "attempt": a}
            log(f"kapasite {key}: {cap[key]['req_per_s']:.0f}/sn (geçerli: {res['valid']})")
            prev["capacity"] = cap
            calib_path(config).write_text(json.dumps(prev, indent=1))
    sc.compose("down", "--remove-orphans", check=False, capture=True)
    if "client" not in prev:
        prev["client"] = client_ceiling(config, cpu)
        calib_path(config).write_text(json.dumps(prev, indent=1))
    sc.compose("down", "--remove-orphans", check=False, capture=True)
    C = {s: float(np.median([v["req_per_s"] for v in cap.values() if v["system"] == s and v["valid"]] or
                            [v["req_per_s"] for v in cap.values() if v["system"] == s])) for s in SYSTEMS}
    prev["C"] = C
    calib_path(config).write_text(json.dumps(prev, indent=1))
    log(f"C: {C}; istemci: {prev['client']}")
    return prev


def client_ceiling(config, cpu) -> dict:
    """İstemcinin tavanı (K30 #2): S3 yığınına sabit hızlar; tavan = ortalama gecikmesi ≤ protokol sınırı olan en
    yüksek hız. Süreç seçenekleri arasından tavanı yüksek olan (eşitlikte az süreç) seçilir."""
    kk, prot = k(config), config.benchmark.protocol
    out = {"rates": list(kk.client_ceiling_rates), "by_procs": {}}
    fresh_stack(config, cpu, "S3api4", "istemci_tavani")
    for procs in kk.client_procs_options:
        rows = []
        for rate in kk.client_ceiling_rates:
            rd = ec.raw_root() / "k30" / "istemci_tavani" / f"p{procs}_r{rate}"
            prof = {"kind": "constant", "rate": rate, "duration": kk.client_ceiling_seconds, "warmup": 3}
            att = measure(config, cpu, rd, prof, {"group": "istemci_tavani", "procs": procs, "rate": rate}, 3, 120, 120,
                          procs=procs)
            R = ec.read_requests(rd)
            R = R[R["phase"] == "olcum"]
            late = ((R["sent_t"] - R["sched_t"]) * 1e3).clip(lower=0)
            rows.append({"rate": rate, "lateness_mean_ms": float(late.mean()), "lateness_p95_ms": float(late.quantile(.95)),
                         "sent_per_s": len(R) / (kk.client_ceiling_seconds - 3), "valid": att["valid"]})
            log(f"istemci p{procs} {rate}/sn: gecikme ort {rows[-1]['lateness_mean_ms']:.1f} ms")
            wait_drained(config, kk.sweep_drain_max_s)
            flush_results(config)
        ok = [r["rate"] for r in rows if r["lateness_mean_ms"] <= prot.lateness_max_ms]
        out["by_procs"][str(procs)] = {"rows": rows, "ceiling": max(ok) if ok else None}
    best = max(kk.client_procs_options, key=lambda p: ((out["by_procs"][str(p)]["ceiling"] or 0), -p))
    out["procs"], out["ceiling"] = int(best), out["by_procs"][str(best)]["ceiling"]
    out["note"] = ("tavan, denenen en yüksek hızda bile aşılmadıysa gerçek tavan daha yüksek olabilir"
                   if out["ceiling"] == max(kk.client_ceiling_rates) else "")
    return out


# ======================================================================== 2) plan (karşılaştırma ölçümünden önce)
def peak_records(low: float, peak: float, ramp: float, plateau: float, window_s: float) -> float:
    """Bir tepenin TTL penceresinde (window_s) broker'da tuttuğu kayıt: durgun kısım + iki rampa + düz tepe."""
    w = 2 * ramp + plateau
    return low * max(window_s - w, 0) + 2 * ramp * (low + peak) / 2 + plateau * peak


def make_plan(config) -> dict:
    kk = k(config)
    cal = json.loads(calib_path(config).read_text())
    C1, C2, C3 = cal["C"]["S1"], cal["C"]["S2api4"], cal["C"]["S3api4"]
    ceil = cal["client"]["ceiling"]
    top = min(kk.sweep_high_factor_c3 * C3, kk.sweep_client_cap * ceil if ceil else np.inf)
    lo = kk.sweep_low_factor_c2 * C2
    rnd = lambda x: int(round(x / kk.sweep_round_to) * kk.sweep_round_to)
    levels = sorted({rnd(x) for x in np.linspace(lo, top, kk.sweep_levels)})
    budget_records = config.redis.broker_memory_warn_ratio * BROKER_MAXMEM_MB * 2**20 / kk.effective_bytes_per_record
    low = rnd(kk.low_factor_c2 * C2) or kk.sweep_round_to
    peaks = {"s1_alti": rnd(kk.peak_below_factor_c1 * C1),
             "s1_ustu": rnd(min((C1 + C3) / 2, kk.sweep_client_cap * ceil if ceil else np.inf))}
    ttl = ec.TTL_S

    def max_plateau(window_s: float) -> int:      # en büyük tepeye (S1 üstü) göre; iki kısa profil aynı biçimde
        best = 0
        for pl in range(0, kk.plateau_max_s + 1, kk.plateau_step_s):
            if peak_records(low, peaks["s1_ustu"], kk.peak_ramp_s, pl, window_s) <= budget_records:
                best = pl
        return best

    # kısa profil tek döngü (peak_cycle_s ≤ TTL): bütün döngü broker'da; dayanıklılıkta en yoğun TTL penceresi
    plateau = max_plateau(min(ttl, kk.peak_cycle_s))
    plateau_end = max_plateau(ttl)
    w = 2 * kk.peak_ramp_s + plateau
    short = {name: {"cycle": [kk.peak_pre_s, w, kk.peak_cycle_s - kk.peak_pre_s - w], "n_cycles": 1, "low": low,
                    "peak": P, "shape": "plateau", "ramp": kk.peak_ramp_s} for name, P in peaks.items()}
    we = 2 * kk.peak_ramp_s + plateau_end
    pre = (kk.endurance_cycle_s - we) // 2
    endurance = {"cycle": [pre, we, kk.endurance_cycle_s - we - pre], "n_cycles": kk.endurance_cycles, "low": low,
                 "peak": peaks["s1_ustu"], "shape": "plateau", "ramp": kk.peak_ramp_s}
    sweep_records = {L: L * kk.sweep_level_seconds for L in levels}
    plan = {"written_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "rule": "K30 (ILERLEME); ızgara karşılaştırma ölçümünden önce",
            "C": cal["C"], "client": {"procs": cal["client"]["procs"], "ceiling": ceil},
            "sweep": {"levels": levels, "level_s": kk.sweep_level_seconds, "warmup_s": kk.sweep_warmup_seconds,
                      "records_per_level": sweep_records,
                      "levels_over_budget": [L for L, n in sweep_records.items() if n > budget_records]},
            "budget_records": int(budget_records), "plateau_s": plateau, "plateau_endurance_s": plateau_end, "peaks": peaks, "short_profiles": short,
            "endurance_profile": endurance,
            "short_profile_records": {n: int(peak_records(low, P, kk.peak_ramp_s, plateau, kk.peak_cycle_s))
                                      for n, P in peaks.items()},
            "breakpoint": {"processed_share": kk.breakpoint_processed_share,
                           "ready_p95_ms": kk.breakpoint_ready_p95_ms},
            "orders": [list(o) for o in ORDERS], "request_timeout_s": kk.request_timeout_s}
    return plan


def plan(config) -> dict:
    p = plan_path(config)
    if p.exists():
        log(f"plan zaten kayıtlı ({p}); değiştirilmez")
        return json.loads(p.read_text())
    pl = make_plan(config)
    p.write_text(json.dumps(pl, indent=1))
    (ec.results_data("") / "step23_k30_plan.json").write_text(json.dumps(pl, indent=1))
    (ec.results_data("") / "step23_k30_calibration.json").write_text(calib_path(config).read_text())
    log(f"plan: tarama {pl['sweep']['levels']}, tepeler {pl['peaks']}, düz tepe {pl['plateau_s']} sn "
        f"(dayanıklılık {pl['plateau_endurance_s']} sn)")
    return pl


def load_plan(config) -> dict:
    return json.loads(plan_path(config).read_text())


# ======================================================================== 3) yük taraması (K30 #3)
def sweep(config):
    kk = k(config)
    pl = load_plan(config)
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    for rep in range(kk.reps):
        for system in ORDERS[rep % len(ORDERS)]:
            todo = [L for L in pl["sweep"]["levels"] if st["done"].get(f"tarama|{system}|{rep}|{L}") is not True]
            if not todo:
                continue
            ec.ensure_disk(log)
            log(f"== tarama {system} r{rep}: yığın; adımlar {todo}")
            fs = fresh_stack(config, cpu, system, f"tarama_{system}")
            log(f"   boşta kapısı: {ec._wait_idle(cpu, config.docker, max_wait_s=600)}")
            for L in todo:
                base = ec.raw_root() / "k30" / "tarama" / system / f"rep{rep}" / f"L{L}"
                first = 0
                while (base.parent / f"{base.name}_a{first}").exists():
                    first += 1
                ok = False
                for a in range(first, first + config.docker.max_retries + 1):
                    rd = base.parent / f"{base.name}_a{a}"
                    prof = {"kind": "constant", "rate": L, "duration": kk.sweep_level_seconds,
                            "warmup": kk.sweep_warmup_seconds}
                    meta = {"group": "tarama", "system": system, "rep": rep, "rate": L, "attempt": a,
                            "health": fs["health"], "overrides": fs["cond"]["overrides"]}
                    att = measure(config, cpu, rd, prof, meta, kk.sweep_warmup_seconds, collect_max_s=1100,
                                  drain_max_s=kk.sweep_drain_max_s)
                    dr = wait_drained(config, kk.sweep_drain_max_s)
                    mem = flush_results(config)
                    att.update({"drain": dr, "broker_after_flush": mem})
                    (rd / "run.json").write_text(json.dumps(att, indent=1, default=str))
                    log(f"   {system} r{rep} {L}/sn a{a}: n={att['n_requests']} hata={att['n_http_errors']} "
                        f"zaman aşımı={att['n_timeouts']} geçersiz pencere %{att['bad_window_share'] * 100:.0f} → "
                        f"{'GEÇERLİ' if att['valid'] else 'GEÇERSİZ'}; boşalma {dr['waited_s']} sn")
                    ec._wait_idle(cpu, config.docker, max_wait_s=180)
                    if att["valid"]:
                        ok = True
                        break
                st["done"][f"tarama|{system}|{rep}|{L}"] = ok or "invalid"
                save_status(config, st)
            ec.save_compose_logs(ec.raw_root() / "k30" / "tarama" / system / f"rep{rep}")
            sc.compose("down", "--remove-orphans", check=False, capture=True)


# ======================================================================== 4) tepe-vadi (K30 #5) ve 5) dayanıklılık (#6)
def peaks(config):
    kk = k(config)
    pl = load_plan(config)
    _patched_run_once_client(config)
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    for rep in range(kk.reps):
        for name in ("s1_alti", "s1_ustu"):
            for system in ORDERS[rep % len(ORDERS)]:
                tag = f"tepe_vadi|{name}|{system}|{rep}"
                if st["done"].get(tag) is True:
                    continue
                res = ec.run_once(config, cpu, "k30/tepe_vadi", f"{name}/{system}", system, overrides_for(config, system),
                                  pl["short_profiles"][name], rep, collect_max_s=1100, drain_max_s=900, idle_wait_s=600)
                st["done"][tag] = res["valid"] or "invalid"
                save_status(config, st)
                sc.compose("down", "--remove-orphans", check=False, capture=True)


def endurance(config):
    pl = load_plan(config)
    _patched_run_once_client(config)
    cpu = sc.make_host_cpu(config)
    st = load_status(config)
    for system in ("S3api4", "S2api4", "S1"):
        tag = f"dayaniklilik|{system}|0"
        if st["done"].get(tag) is True:
            continue
        res = ec.run_once(config, cpu, "k30/dayaniklilik", system, system, overrides_for(config, system),
                          pl["endurance_profile"], 0, collect_max_s=1100, drain_max_s=900, idle_wait_s=1800)
        st["done"][tag] = res["valid"] or "invalid"
        save_status(config, st)
        sc.compose("down", "--remove-orphans", check=False, capture=True)


def smoke(config) -> bool:
    """Duman denemesi (zincirin başında): S3 yığını, 100/sn × 10 sn, zaman aşımı + ulimit'li istemci, boşaltma ve
    temizleme. Başarısızsa zincir durur (ölçüm saatleri bozuk kodla harcanmasın). Veri ölçüm sayılmaz."""
    cpu = sc.make_host_cpu(config)
    fresh_stack(config, cpu, "S3api4", "duman")
    rd = ec.raw_root() / "k30" / "duman" / time.strftime("%H%M%S")
    att = measure(config, cpu, rd, {"kind": "constant", "rate": 100, "duration": 10, "warmup": 2},
                  {"group": "duman"}, 2, 120, 120, procs=2)
    dr = wait_drained(config, 120)
    mem = flush_results(config)
    left = broker("redis-cli", "--scan", "--pattern", f"{config.redis.result_key_prefix}*")
    sc.compose("down", "--remove-orphans", check=False, capture=True)
    ok = bool(att["rc"] == 0 and att["n_requests"] >= 950 and att["n_http_errors"] == 0 and dr["drained"] and not left)
    log(f"duman: rc={att['rc']} n={att['n_requests']} hata={att['n_http_errors']} boşalma={dr} bellek={mem} "
        f"kalan kayıt={len(left.split()) if left else 0} → {'TAMAM' if ok else 'BAŞARISIZ'}")
    return ok


if __name__ == "__main__":
    config = load_config()
    a = sys.argv[1:] or ["status"]
    if a[0] == "smoke":
        sys.exit(0 if smoke(config) else 1)
    elif a[0] == "calibrate":
        calibrate(config)
    elif a[0] == "plan":
        print(json.dumps(plan(config), indent=1))
    elif a[0] == "sweep":
        sweep(config)
    elif a[0] == "peaks":
        peaks(config)
    elif a[0] == "endurance":
        endurance(config)
    elif a[0] == "all":
        calibrate(config)
        plan(config)
        sweep(config)
        peaks(config)
        endurance(config)
    elif a[0] == "status":
        for kk_, v in load_status(config)["done"].items():
            print(("✓ " if v is True else "✗ ") + kk_)
