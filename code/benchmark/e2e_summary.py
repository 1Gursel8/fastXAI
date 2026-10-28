"""Adım 23 — Ham koşumlardan (code/artifacts/step23/raw/, git dışı) rapor verisi (results/step23_uctan_uca/, git'te; K28 #4).

    .venv/bin/python -m benchmark.e2e_summary [e2e] [priority]

Tanımlar (adım 22 ile aynı):
  ilk yanıt        = t_first − sent_t (istemcinin gönderimi → yanıtın gelişi)
  açıklama hazır   = S1 ve ön açıklama sunulan: ilk yanıt; sunulamayan (pending): acil worker'ın sonucu yazdığı an − sent_t
  kendi açıklaması = S3'te ön açıklama sunulan: doğrulamanın bittiği an − sent_t; diğerleri: açıklama hazır
Sunucu zaman damgaları (completed_at) ile istemci saati aynı VM saati (konteynerler aynı çekirdeği paylaşır).
Pencere: gönderim zamanına (sched_t) göre. Sınıra yakın: |logit(p) − logit(eşik)| < δ (K4; p yanıttaki olasılık,
6 hane — sınırda yuvarlama farkı olabilir, öncelik kümesi sunucunun kendi tam p'siyle seçilir).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import load_config
from benchmark.e2e_compare import STEP23, raw_root, read_requests, step23_dir
from benchmark.report_style import step_dirs

SAMPLE_EVERY = 20                  # %5 istek örneklemi (K28 #4): genel sıra i % 20 == 0
GROUPS = {"api": "API", "worker-urgent": "acil worker'lar", "worker-verify": "doğrulama worker'ı",
          "worker-dispatch": "sevkiyat + Beat", "beat": "sevkiyat + Beat", "redis-broker": "broker Redis",
          "redis-cache": "cache Redis"}
GROUP_KEYS = {"API": "api", "acil worker'lar": "urgent", "doğrulama worker'ı": "verify", "sevkiyat + Beat": "dispatch",
              "broker Redis": "broker", "cache Redis": "cache"}


def q(s: pd.Series, p: float) -> float:
    s = s.dropna()
    return float(np.percentile(s, p)) if len(s) else np.nan


def group_of(container: str) -> str:
    for k, v in GROUPS.items():
        if k in container:
            return GROUP_KEYS[v]
    return "diger"


def band(config):
    from app.models.decision import load_record
    from app.models.xgboost_model import XGBModel, model_dir
    v = XGBModel.load(model_dir(config)).version
    rec = load_record(config, v)
    return float(rec["decision_threshold"]), float(rec["band"]["delta"]), v


def enrich(R: pd.DataFrame, t0: float, thr: float, delta: float, procs: int = 2) -> pd.DataFrame:
    from app.models.decision import is_near_boundary
    R = R.copy()
    R["i_global"] = R["i"] * procs + R["proc"]
    R["t_rel"] = R["sched_t"] - t0
    R["first_ms"] = (R["t_first"] - R["sent_t"]) * 1e3
    R["served"] = R["stage0"] == "preliminary"
    R["pending"] = R["stage0"] == "pending"
    ok = R["http"] == 200
    R["ready_ms"] = np.where(R["pending"], (R["final_completed_at"] - R["sent_t"]) * 1e3, R["first_ms"])
    R.loc[~ok, "ready_ms"] = np.nan
    R["own_ms"] = np.where(R["served"], (R["verified_at"] - R["sent_t"]) * 1e3, R["ready_ms"])
    R["hit"] = R["served"] | (R["served_reason"] == "gated_by_margin")
    p = R["probability"].astype(float).clip(1e-9, 1 - 1e-9)
    R["near"] = np.where(R["probability"].notna(), is_near_boundary(p.to_numpy(), thr, delta), False)
    return R


def docker_seconds(S: pd.DataFrame, t0: float) -> pd.DataFrame:
    """Konteyner akışından saniyelik CPU (çekirdek) ve bellek (MB), konteyner grubu başına."""
    if not len(S):
        return pd.DataFrame()
    S = S.sort_values(["container", "t"]).copy()
    S["grp"] = S["container"].map(group_of)
    S["cores"] = S.groupby("container")["cpu_ns"].diff() / S.groupby("container")["t"].diff() / 1e9
    S["sec"] = np.floor(S["t"] - t0).astype(int)
    per = S.groupby(["sec", "container", "grp"]).agg(cores=("cores", "mean"), mem=("mem_mb", "last")).reset_index()
    # Konteynerler farklı anlarda örneklenir; bir saniyede eksik kalan konteyner toplamı sahte biçimde düşürür
    # (ilk sürümde bellek toplamında sıfıra inen çizgiler). Her konteyner saniye ızgarasına yerleştirilir ve
    # en çok 5 sn'lik boşluk önceki değerle doldurulur.
    secs = np.arange(per["sec"].min(), per["sec"].max() + 1)
    filled = []
    for (c, grp), q in per.groupby(["container", "grp"]):
        q = q.set_index("sec")[["cores", "mem"]].reindex(secs[(secs >= q["sec"].min()) & (secs <= q["sec"].max())])
        filled.append(q.ffill(limit=5).assign(container=c, grp=grp).rename_axis("sec").reset_index())
    per = pd.concat(filled, ignore_index=True)
    g = per.groupby(["sec", "grp"]).agg(cores=("cores", "sum"), mem=("mem", "sum")).reset_index()
    W = g.pivot(index="sec", columns="grp", values=["cores", "mem"])
    W.columns = [f"{'cpu' if a == 'cores' else 'mem'}_{b}" for a, b in W.columns]
    W["cpu_total"] = W[[c for c in W if c.startswith("cpu_")]].sum(axis=1, min_count=1)
    W["mem_total"] = W[[c for c in W if c.startswith("mem_") and c != "mem_total"]].sum(axis=1, min_count=1)
    return W.reset_index()


def per_second(R: pd.DataFrame, snaps: pd.DataFrame, D: pd.DataFrame, H: pd.DataFrame, t0: float) -> pd.DataFrame:
    R = R.assign(sec=np.floor(R["t_rel"]).astype(int))
    g = R.groupby("sec")
    out = pd.DataFrame({"sent": g.size(), "errors": g["http"].apply(lambda s: int((s != 200).sum())),
                        "served": g["served"].sum(), "pending": g["pending"].sum(),
                        "first_p50": g["first_ms"].median(), "first_p95": g["first_ms"].quantile(0.95),
                        "first_p99": g["first_ms"].quantile(0.99), "ready_p95": g["ready_ms"].quantile(0.95),
                        "own_p50": g["own_ms"].median(), "lateness_ms": g.apply(
                            lambda x: ((x["sent_t"] - x["sched_t"]) * 1e3).clip(lower=0).mean())}).reset_index()
    if len(snaps):
        s = snaps.assign(sec=np.floor(snaps["t"] - t0).astype(int)).groupby("sec").last().reset_index()
        cols = [c for c in ("urgent_depth", "verify_depth", "pending_verify", "pending_near", "broker_used_mb",
                            "broker_rss_mb", "broker_keys", "vm_memavailable_mb", "aof_current_size",
                            "aof_rewrite_in_progress", "tick_backpressure") if c in s]
        out = out.merge(s[["sec"] + cols], on="sec", how="outer")
    if len(D):
        out = out.merge(D, on="sec", how="left")
    if len(H):
        h = H.assign(sec=np.floor(H["t"] - t0).astype(int)).groupby("sec")["external"].mean().rename("host_external_cpu")
        out = out.merge(h.reset_index(), on="sec", how="left")
    return out.sort_values("sec")


def windows30(R: pd.DataFrame, sec: pd.DataFrame, Wv: pd.DataFrame) -> pd.DataFrame:
    """Spec §7.3'ün 30 sn'lik anlık görüntüleri: gecikme, CPU, RAM, hit/served, kuyruklar, tutarsızlık."""
    R = R.assign(w=(R["t_rel"] // 30).astype(int))
    g = R.groupby("w")
    W = pd.DataFrame({"t_rel": g["t_rel"].min().apply(lambda v: 30 * (v // 30)), "n": g.size(),
                      "rate": g.size() / 30.0, "first_p50": g["first_ms"].median(),
                      "first_p95": g["first_ms"].quantile(0.95), "first_p99": g["first_ms"].quantile(0.99),
                      "ready_p50": g["ready_ms"].median(), "ready_p95": g["ready_ms"].quantile(0.95),
                      "ready_p99": g["ready_ms"].quantile(0.99), "own_p50": g["own_ms"].median(),
                      "own_p95": g["own_ms"].quantile(0.95), "hit_rate": g["hit"].mean(), "served_rate": g["served"].mean(),
                      "discrepancy_rate": g["top1_changed"].mean(),
                      "near_share": g["near"].mean(), "errors": g["http"].apply(lambda s: int((s != 200).sum())),
                      "phase": g["phase"].agg(lambda s: s.mode().iat[0]), "cycle": g["cycle"].min()}).reset_index()
    S = sec.assign(w=(sec["sec"] // 30).astype(int))
    agg = {c: "mean" for c in S if c.startswith(("cpu_", "mem_")) or c in ("host_external_cpu", "broker_used_mb",
                                                                           "vm_memavailable_mb")}
    agg.update({c: "max" for c in ("urgent_depth", "verify_depth", "pending_verify", "pending_near") if c in S})
    W = W.merge(S.groupby("w").agg(agg).reset_index(), on="w", how="left")
    if len(Wv):
        W = W.merge(Wv[["window", "valid", "bad_cpu", "bad_lateness"]].rename(columns={"window": "w"}), on="w", how="left")
    return W


def cycles(R: pd.DataFrame, sec: pd.DataFrame, cyc_len: float) -> pd.DataFrame:
    rows = []
    for (c, ph), g in R.groupby(["cycle", "phase"]):
        s = sec[(sec["sec"] >= c * cyc_len) & (sec["sec"] < (c + 1) * cyc_len)]
        rows.append({"cycle": int(c), "phase": ph, "n": len(g), "first_p50": q(g["first_ms"], 50),
                     "first_p99": q(g["first_ms"], 99), "ready_p95": q(g["ready_ms"], 95), "ready_p99": q(g["ready_ms"], 99),
                     "own_p50": q(g["own_ms"], 50), "own_p95": q(g["own_ms"], 95),
                     "urgent_treeshap_ms": g.loc[g["pending"], "urgent_treeshap_ms"].mean(),
                     "served_rate": g["served"].mean(),
                     "discrepancy_rate": g["top1_changed"].mean(),
                     "cpu_total_mean": s["cpu_total"].mean() if "cpu_total" in s else np.nan,
                     "mem_total_end": s["mem_total"].dropna().iloc[-1] if "mem_total" in s and s["mem_total"].notna().any()
                     else np.nan,
                     "broker_used_mb_end": s["broker_used_mb"].dropna().iloc[-1]
                     if "broker_used_mb" in s and s["broker_used_mb"].notna().any() else np.nan})
    return pd.DataFrame(rows)


def slope_per_hour(x: pd.Series, y: pd.Series) -> float:
    m = x.notna() & y.notna()
    if m.sum() < 10:
        return np.nan
    return float(np.polyfit(x[m] / 3600.0, y[m], 1)[0])


def system_summary(system: str, R: pd.DataFrame, sec: pd.DataFrame, cyc: pd.DataFrame, run: dict, prof: dict) -> dict:
    ok = R["http"] == 200
    total_s = prof["n_cycles"] * sum(prof["cycle"])
    peak = R[R["phase"] == "tepe"]
    d = {"system": system, "n_requests": len(R), "n_scheduled": run.get("n_scheduled"), "rate_mean": len(R) / total_s,
         "n_http_errors": int((~ok).sum()), "http_error_share": float((~ok).mean()),
         "n_retried": int(R["retried"].fillna(0).sum()), "served_share": float(R["served"].mean()),
         "hit_share": float(R["hit"].mean()), "near_share": float(R["near"].mean())}
    for col, name in (("first_ms", "first"), ("ready_ms", "ready"), ("own_ms", "own")):
        for p in (50, 95, 99):
            d[f"{name}_p{p}"] = q(R.loc[ok, col], p)
            d[f"{name}_peak_p{p}"] = q(peak.loc[peak["http"] == 200, col], p)
    need = R[R["need"].fillna("").astype(str) != ""]
    d["n_need_collect"] = len(need)
    d["unresolved"] = int((need["resolved"] == 0).sum())
    ver = R[R["need"] == "verification"]
    d["n_verification"] = len(ver)
    d["verified_share"] = float((ver["resolved"] == 1).mean()) if len(ver) else np.nan
    d["discrepancy_rate"] = float(ver["top1_changed"].mean()) if len(ver) else np.nan
    d["discrepancy_rate_near"] = float(ver.loc[ver["near"], "top1_changed"].mean()) \
        if len(ver) and ver["near"].any() else np.nan
    for p in (50, 95, 99):
        d[f"verify_delay_s_p{p}"] = q((ver["verified_at"] - ver["sent_t"]), p) if len(ver) else np.nan
    d["verify_delay_s_max"] = float((ver["verified_at"] - ver["sent_t"]).max()) if len(ver) else np.nan
    if "cpu_total" in sec:
        c30 = sec.set_index("sec")["cpu_total"].rolling(30, min_periods=20).mean()
        d["cpu_peak_cores_30s"] = float(c30.max())
        d["cpu_core_seconds"] = float(sec["cpu_total"].sum())
        d["cpu_ms_per_request"] = d["cpu_core_seconds"] * 1e3 / max(1, len(R))
        d["cpu_mean_cores"] = float(sec["cpu_total"].mean())
    for c in [c for c in sec if c.startswith("mem_")]:
        after = sec[sec["sec"] >= sum(prof["cycle"])]              # 1. döngüden sonra (ısınma/önbellek dolumu hariç)
        d[f"{c}_slope_mb_per_h"] = slope_per_hour(after["sec"], after[c])
        d[f"{c}_max"] = float(sec[c].max())
    if "broker_used_mb" in sec:
        d["broker_used_mb_max"] = float(sec["broker_used_mb"].max())
    if "vm_memavailable_mb" in sec:
        d["vm_memavailable_mb_min"] = float(sec["vm_memavailable_mb"].min())
    tp = cyc[cyc["phase"] == "tepe"].sort_values("cycle")
    if len(tp) > 1:
        d["peak_first_p99_slope_per_cycle"] = float(np.polyfit(tp["cycle"], tp["first_p99"], 1)[0])
        d["peak_ready_p99_slope_per_cycle"] = float(np.polyfit(tp["cycle"], tp["ready_p99"], 1)[0])
        if tp["urgent_treeshap_ms"].notna().sum() > 1:
            d["treeshap_drift_last_vs_first"] = float(tp["urgent_treeshap_ms"].iloc[-1] / tp["urgent_treeshap_ms"].iloc[0] - 1)
    d.update({"bad_window_share": run.get("bad_window_share"), "host_external_cpu_mean": run.get("host_external_cpu_mean"),
              "valid": run.get("valid"), "attempt": run.get("attempt")})
    return d


def latest_valid(group_dir: Path) -> Path | None:
    """Koşulun geçerli son denemesi; yoksa son deneme."""
    runs = sorted(group_dir.glob("rep*_a*"), key=lambda p: (p.name.split("_a")[0], int(p.name.split("_a")[1])))
    good = [p for p in runs if (p / "run.json").exists() and json.loads((p / "run.json").read_text()).get("valid")]
    return good[-1] if good else (runs[-1] if runs else None)


def conditions_record(config, extra: dict) -> dict:
    from benchmark.ablation import conditions
    return conditions(config, extra)


# ======================================================================== uzun koşum
def summarize_e2e(config) -> list:
    raw = raw_root() / "e2e"
    out = step_dirs(f"{STEP23}/e2e")["data"]
    thr, delta, mv = band(config)
    secs, wins, cycs, summ, samples, runs = [], [], [], [], [], []
    for system in ("S3api4", "S2api4", "S1"):
        rd = latest_valid(raw / system)
        if rd is None:
            continue
        run = json.loads((rd / "run.json").read_text())
        cj = run["client"]
        prof, t0 = cj["profile"], cj["t0"]
        R = enrich(read_requests(rd), t0, thr, delta)
        snaps = pd.read_csv(rd / "snapshots.csv") if (rd / "snapshots.csv").exists() else pd.DataFrame()
        S = pd.read_csv(rd / "docker_stats.csv.gz") if (rd / "docker_stats.csv.gz").exists() else pd.DataFrame()
        H = pd.read_csv(rd / "host_cpu.csv") if (rd / "host_cpu.csv").exists() else pd.DataFrame()
        Wv = pd.read_csv(rd / "windows_validity.csv") if (rd / "windows_validity.csv").exists() else pd.DataFrame()
        D = docker_seconds(S, t0)
        sec = per_second(R, snaps, D, H, t0)
        sec = sec[(sec["sec"] >= 0)]
        W = windows30(R, sec, Wv)
        C = cycles(R, sec, sum(prof["cycle"]))
        summ.append(system_summary(system, R, sec, C, run, prof))
        for df, lst in ((sec, secs), (W, wins), (C, cycs)):
            lst.append(df.assign(system=system))
        cols = ["system", "i_global", "cycle", "phase", "t_rel", "http", "retried", "stage0", "decision", "tree_kind",
                "served_reason", "near", "first_ms", "ready_ms", "own_ms", "urgent_treeshap_ms", "urgent_queue_wait_ms",
                "verify_batch_size", "top1_changed", "resolved"]
        samples.append(R[R["i_global"] % SAMPLE_EVERY == 0].assign(system=system)[cols])
        runs.append({k: run.get(k) for k in ("system", "attempt", "valid", "rc", "seconds", "n_requests", "n_scheduled",
                                             "n_http_errors", "n_retried", "bad_window_share", "host_external_cpu_mean",
                                             "max_sample_gap_s", "gate", "disk", "image", "git", "overrides",
                                             "broker_maxmemory")} | {"t0": t0, "profile": prof, "run_dir": rd.name})
        print(system, "özetlendi", rd, flush=True)
    paths = []
    for name, lst in (("step23_e2e_seconds.csv.gz", secs), ("step23_e2e_windows30.csv", wins),
                      ("step23_e2e_cycles.csv", cycs), ("step23_e2e_requests_sample.csv.gz", samples)):
        if lst:
            p = out / name
            pd.concat(lst, ignore_index=True).to_csv(p, index=False, float_format="%.4f")
            paths.append(p)
    if summ:
        p = out / "step23_e2e_summary.csv"
        pd.DataFrame(summ).to_csv(p, index=False, float_format="%.5f")
        paths.append(p)
        p = out / "step23_e2e_runs.json"
        p.write_text(json.dumps({"conditions": conditions_record(config, {
            "image": "fastxai:step23", "systems": "S3 = ideal Fast-XAI, API 4 süreç; S2 = asenkron önbelleksiz, API 4 süreç; "
                                                 "S1 = senkron saf TreeSHAP, API 5 süreç",
            "cpuset": "sistem 0–5, istemci 6–7 (2 süreç)", "result_ttl_s": 1200, "broker_maxmemory": "1536mb",
            "band": {"threshold": thr, "delta": delta}, "model_version": mv}), "runs": runs}, indent=1, default=str))
        paths.append(p)
    return paths


# ======================================================================== öncelik ölçümü
def summarize_priority(config) -> list:
    raw = raw_root() / "oncelik"
    out = step_dirs(f"{STEP23}/oncelik")["data"]
    thr, delta, mv = band(config)
    rows, qrows, ts, runs, samples = [], [], [], [], []
    for cond_dir in sorted(raw.glob("*")):
        cond = cond_dir.name
        reps = sorted({p.name.split("_a")[0] for p in cond_dir.glob("rep*_a*")})
        for rep in reps:
            rd = latest_valid_rep(cond_dir, rep)
            if rd is None:
                continue
            run = json.loads((rd / "run.json").read_text())
            cj = run["client"]
            t0 = cj["t0"]
            R = enrich(read_requests(rd), t0, thr, delta)
            V = R[R["need"] == "verification"].copy()
            V["delay_s"] = V["verified_at"] - V["sent_t"]
            for grp, g in (("sinira_yakin", V[V["near"]]), ("uzak", V[~V["near"]]), ("hepsi", V)):
                for sub, gg in (("hepsi", g), ("ana_neden_degisen", g[g["top1_changed"] == 1.0])):
                    rows.append({"cond": cond, "rep": rep, "group": grp, "subset": sub, "n": len(gg),
                                 "unresolved": int((gg["resolved"] == 0).sum()),
                                 "delay_mean_s": float(gg["delay_s"].mean()), "delay_p50_s": q(gg["delay_s"], 50),
                                 "delay_p95_s": q(gg["delay_s"], 95), "delay_p99_s": q(gg["delay_s"], 99),
                                 "delay_max_s": float(gg["delay_s"].max()) if len(gg) else np.nan})
                    if sub == "hepsi" or grp != "hepsi":
                        for p in range(1, 100):
                            qrows.append({"cond": cond, "rep": rep, "group": grp, "subset": sub, "q": p,
                                          "delay_s": q(gg["delay_s"], p)})
            pk = R[R["phase"] == "tepe"]
            sn = pd.read_csv(rd / "snapshots.csv") if (rd / "snapshots.csv").exists() else pd.DataFrame()
            if len(sn):
                s = sn.assign(t_rel=sn["t"] - t0)[["t_rel", "pending_verify", "pending_near", "urgent_depth",
                                                    "verify_depth"]]
                ts.append(s.assign(cond=cond, rep=rep))
            runs.append({"cond": cond, "rep": rep, "attempt": run["attempt"], "valid": run["valid"],
                         "n_requests": len(R), "n_http_errors": int((R["http"] != 200).sum()),
                         "n_retried": int(R["retried"].fillna(0).sum()), "served_share": float(R["served"].mean()),
                         "near_share_served": float(R.loc[R["served"], "near"].mean()),
                         # D6: sunucunun öncelik etiketi (tam p) ↔ istemcide yanıttaki 6 haneli p'den hesaplanan bant
                         "near_label_agreement": float((R.loc[R["verification_priority"].notna(), "near"] ==
                                                        (R.loc[R["verification_priority"].notna(), "verification_priority"]
                                                         == "near_boundary")).mean())
                         if R["verification_priority"].notna().any() else np.nan,
                         "peak_first_p95_ms": q(pk["first_ms"], 95), "peak_ready_p95_ms": q(pk["ready_ms"], 95),
                         "pending_max": float(sn["pending_verify"].max()) if len(sn) else np.nan,
                         "bad_window_share": run.get("bad_window_share"),
                         "host_external_cpu_mean": run.get("host_external_cpu_mean"),
                         "urgent_treeshap_peak_ms": float(pk.loc[pk["pending"], "urgent_treeshap_ms"].mean())})
            samples.append(R[R["i_global"] % SAMPLE_EVERY == 0].assign(cond=cond, rep=rep)[
                ["cond", "rep", "i_global", "phase", "t_rel", "stage0", "near", "first_ms", "ready_ms", "own_ms",
                 "top1_changed", "resolved"]])
            print("öncelik", cond, rep, "özetlendi", flush=True)
    paths = []
    for name, lst in (("step23_priority_delays.csv", rows), ("step23_priority_quantiles.csv", qrows),
                      ("step23_priority_runs.csv", runs)):
        if lst:
            p = out / name
            pd.DataFrame(lst).to_csv(p, index=False, float_format="%.5f")
            paths.append(p)
    for name, lst in (("step23_priority_timeseries.csv.gz", ts), ("step23_priority_requests_sample.csv.gz", samples)):
        if lst:
            p = out / name
            pd.concat(lst, ignore_index=True).to_csv(p, index=False, float_format="%.4f")
            paths.append(p)
    if runs:
        calib_f = step23_dir(config) / "load" / "calibration.json"
        p = out / "step23_priority.json"
        p.write_text(json.dumps({"conditions": conditions_record(config, {
            "image": "fastxai:step23", "system": "S3 ideal, API 4 süreç", "result_ttl_s": 1200,
            "profile": json.loads(calib_f.read_text())["priority_profile"] if calib_f.exists() else None,
            "band": {"threshold": thr, "delta": delta}, "model_version": mv,
            "conds": {"oncelik_acik": "verification.prioritize_near_boundary: true (adım 23 sistemi)",
                      "oncelik_kapali": "false (adım 16–22 davranışı)"}})}, indent=1, default=str))
        paths.append(p)
    return paths


# ======================================================================== bellek ölçümü (D8)
def summarize_memory(config) -> list:
    """Broker'da istek başına bayt ve VM belleği (S3api4, sabit 400/sn × 3 dk): profilin belleğe göre seçilmesinin verisi."""
    from benchmark.e2e_compare import MEM_PROBE
    rd = raw_root() / MEM_PROBE["group"] / MEM_PROBE["cond"] / "rep0_a0"
    if not (rd / "run.json").exists():
        return []
    out = step_dirs(f"{STEP23}/bellek")["data"]
    run = json.loads((rd / "run.json").read_text())
    t0 = run["client"]["t0"]
    s = pd.read_csv(rd / "snapshots.csv")
    s = s.assign(t_rel=s["t"] - t0)
    R = read_requests(rd)
    R = R.assign(sec=np.floor(R["sched_t"] - t0).astype(int))
    sent = R.groupby("sec").size().cumsum().rename("requests_cum").reset_index()
    s["sec"] = np.floor(s["t_rel"]).astype(int)
    s = s.merge(sent, on="sec", how="left")
    s["requests_cum"] = s["requests_cum"].ffill().fillna(0)
    D = docker_seconds(pd.read_csv(rd / "docker_stats.csv.gz"), t0)
    s = s.merge(D, on="sec", how="left")
    cols = ["t_rel", "requests_cum", "broker_used_mb", "broker_rss_mb", "broker_keys", "pending_verify", "pending_near",
            "aof_current_size", "vm_memtotal_mb", "vm_memavailable_mb", "vm_memfree_mb", "vm_cached_mb"] + \
        [c for c in D.columns if c.startswith("mem_")]
    p1 = out / "step23_memory_probe.csv"
    s[[c for c in cols if c in s]].to_csv(p1, index=False, float_format="%.3f")
    calib_f = step23_dir(config) / "load" / "calibration.json"
    cal = json.loads(calib_f.read_text()) if calib_f.exists() else {}
    # kayıt boyutları (ölçüm sırasında broker'da MEMORY USAGE ile; verilenKararlarAdim23 D8)
    rec = {"served_record_bytes": 3848, "pending_record_bytes": 2240, "notification_bytes_per_event": 119,
           "note": "redis-cli MEMORY USAGE, duman testinde 5 örnek kayıt (S3api4)"}
    p2 = out / "step23_memory_probe.json"
    p2.write_text(json.dumps({"conditions": conditions_record(config, {
        "image": "fastxai:step23", "system": "S3 ideal, API 4 süreç", "load": "açık döngü, sabit 400 istek/sn × 180 sn",
        "result_ttl_s": 1200, "broker_maxmemory": "512mb (ölçümde 1536mb)"}),
        "run": {k: run.get(k) for k in ("n_requests", "n_http_errors", "bad_window_share", "host_external_cpu_mean",
                                        "valid")}, "memory": cal.get("memory"), "record_sizes": rec,
        "k28_profile": {"cycle": [720, 360, 720], "low_C": 0.15, "peak_C": 1.2}, "chosen_profile": cal.get("e2e_profile")},
        indent=1, default=str))
    return [p1, p2]


def latest_valid_rep(cond_dir: Path, rep: str) -> Path | None:
    runs = sorted(cond_dir.glob(f"{rep}_a*"), key=lambda p: int(p.name.split("_a")[1]))
    good = [p for p in runs if (p / "run.json").exists() and json.loads((p / "run.json").read_text()).get("valid")]
    return good[-1] if good else None


def runs_table(config) -> list:
    """Bütün denemeler (geçersizler dahil; adım 22 denetimi: hiçbir deneme silinmez)."""
    rows = []
    for rj in sorted(list(raw_root().glob("*/*/rep*_a*/run.json")) +
                     list((step23_dir(config) / "raw.noindex").glob("*/*/rep*_a*/run.json"))):
        r = json.loads(rj.read_text())
        if "group" not in r:          # adım 22 istemcisinin kalibrasyon koşumları (run_tests)
            rows.append({"group": rj.parts[-4], "cond": rj.parts[-3], "run": rj.parts[-2], "valid": r.get("valid"),
                         "n_requests": r.get("n_requests"), "host_external_cpu_mean": r.get("host_external_cpu_mean")})
            continue
        rows.append({"group": r["group"], "cond": r["cond"], "run": rj.parts[-2], "valid": r.get("valid"), "rc": r.get("rc"),
                     "seconds": r.get("seconds"), "n_requests": r.get("n_requests"), "n_http_errors": r.get("n_http_errors"),
                     "n_retried": r.get("n_retried"), "bad_window_share": r.get("bad_window_share"),
                     "host_external_cpu_mean": r.get("host_external_cpu_mean"), "max_sample_gap_s": r.get("max_sample_gap_s"),
                     "idle_wait_s": (r.get("gate") or {}).get("waited_s"), "disk_free_gb": (r.get("disk") or {}).get("free_gb")})
    p = step_dirs(STEP23)["data"] / "step23_runs.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return [p]


def stall_scan_run(rd: Path) -> dict:
    """Bir koşumda takılma taraması (verilenKararlarAdim23 D13): 10 sn pencerede ilk yanıt p95, döngü tepeleri,
    hata / çözülmeyen, konteyner yeniden başlaması (CPU sayacının geri gitmesi), API belleği. Protokolün pencere
    ölçütleri sistemin yanıt süresine bakmadığı için ayrı tutulur; yalnızca raporlanır, geçerliliği değiştirmez."""
    run = json.loads((rd / "run.json").read_text())
    cj = run.get("client") or {}
    t0 = cj.get("t0")
    R = read_requests(rd)
    if not len(R) or t0 is None:
        return {}
    first = (R["t_first"] - R["sent_t"]) * 1e3
    w = ((R["sent_t"] - t0) // 10).astype(int)
    W = first.groupby(w).quantile(0.95)
    row = {"group": run.get("group"), "cond": run.get("cond"), "run": rd.name, "valid": run.get("valid"),
           "n_requests": len(R), "n_http_errors": int((R["http"] != 200).sum()),
           "n_unresolved": int((R["resolved"] != 1).sum()) if "resolved" in R else None,
           "n_windows10": len(W), "windows_p95_over_100ms": int((W > 100).sum()),
           "windows_p95_over_1s": int((W > 1000).sum()), "worst_window_p95_ms": float(W.max()),
           "max_first_ms": float(first.max()), "first_p95_ms": float(first.quantile(0.95)),
           "first_p99_ms": float(first.quantile(0.99))}
    restarts, api_mem = [], (np.nan, np.nan)
    if (rd / "docker_stats.csv.gz").exists():
        S = pd.read_csv(rd / "docker_stats.csv.gz").sort_values("t")
        restarts = sorted(c for c, g in S.groupby("container") if (g["cpu_ns"].diff() < 0).any())
        a = S[S["container"].str.contains("api")]
        if len(a):
            api_mem = (float(a["mem_mb"].iloc[0]), float(a["mem_mb"].iloc[-1]))
    row.update({"container_restarts": ";".join(restarts) or "", "api_mem_start_mb": api_mem[0],
                "api_mem_end_mb": api_mem[1]})
    peak = R["phase"] == "tepe"
    for c, g in first[peak].groupby(R.loc[peak, "cycle"]):
        row[f"cycle{int(c) + 1}_peak_p95_ms"] = float(g.quantile(0.95))
        row[f"cycle{int(c) + 1}_peak_max_ms"] = float(g.max())
    return row


def stall_scan(config) -> list:
    rows = []
    for rj in sorted(raw_root().glob("*/*/rep*_a*/run.json")):
        if rj.parts[-4] not in ("e2e", "oncelik"):
            continue
        r = stall_scan_run(rj.parent)
        if r:
            rows.append(r)
            print(f"takılma taraması: {r['group']}/{r['cond']}/{r['run']} → p95>1 sn pencere {r['windows_p95_over_1s']}, "
                  f"hata {r['n_http_errors']}, en uzun {r['max_first_ms']:.0f} ms")
    p = step_dirs(STEP23)["data"] / "step23_stall_scan.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return [p]


if __name__ == "__main__":
    cfg = load_config()
    what = sys.argv[1:] or ["priority", "e2e"]
    paths = runs_table(cfg) + summarize_memory(cfg) + stall_scan(cfg)
    if "priority" in what:
        paths += summarize_priority(cfg)
    if "e2e" in what:
        paths += summarize_e2e(cfg)
    for p in paths:
        print(p)
