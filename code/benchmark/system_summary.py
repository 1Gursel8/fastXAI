"""Adım 22 — Sistem ölçümlerinin ham verisinden (raw/<grup>/<koşul>/<tekrar>/) özet tablolar. Ölçüm yapmaz.

    .venv/bin/python -m benchmark.system_summary

Tanımlar (K19 §2):
  first_ms     ilk yanıt: istemcinin gönderdiği an → yanıtın geldiği an (karar + varsa ön açıklama)
  ready_ms     açıklamanın hazır olması: S1 ve sunulan (S3) için ilk yanıt; bekleyen (S2/S3) için acil worker'ın sonucu
               yazdığı an (sunucu zaman damgası, final.completed_at) − gönderim. İstemci ile sunucu aynı VM saatini paylaşır.
  own_true_ms  S3'te ön açıklama sunulanların KENDİ gerçek açıklaması: doğrulamanın bittiği an − gönderim
  CPU          sistem konteynerlerinin (istemci HARİÇ) Docker cgroup CPU süresi; çekirdek cinsinden (1,0 = bir çekirdek)
Kapalı döngüde ilk 5 sn ısınma olarak dışarıda bırakılır. Yalnızca GEÇERLİ koşumlar özetlenir (geçersizler ayrıca listelenir).
"""
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)
WARMUP_S = 5.0
PCTS = (50, 95, 99)


def pct(a, prefix) -> dict:
    a = np.asarray(pd.Series(a).dropna(), float)
    if not len(a):
        return {f"{prefix}_p{p}": np.nan for p in PCTS} | {f"{prefix}_max": np.nan, f"{prefix}_mean": np.nan}
    out = {f"{prefix}_p{p}": float(np.percentile(a, p)) for p in PCTS}
    out[f"{prefix}_max"] = float(a.max())
    out[f"{prefix}_mean"] = float(a.mean())
    return out


def add_times(R: pd.DataFrame, system: str) -> pd.DataFrame:
    R = R.copy()
    R["first_ms"] = (R["t_first"] - R["t_send"]) * 1e3
    ready = R["first_ms"].copy()
    if "final_completed_at" in R:
        pend = R["stage0"] == "pending"
        ready[pend] = (R.loc[pend, "final_completed_at"] - R.loc[pend, "t_send"]) * 1e3
    R["ready_ms"] = ready
    if "verified_at" in R:
        R["own_true_ms"] = np.where(R["stage0"] == "preliminary", (R["verified_at"] - R["t_send"]) * 1e3, np.nan)
        if system.startswith("S1"):
            R["own_true_ms"] = R["ready_ms"]
        else:
            R.loc[R["stage0"] != "preliminary", "own_true_ms"] = R.loc[R["stage0"] != "preliminary", "ready_ms"]
    else:
        R["own_true_ms"] = R["ready_ms"]
    return R


def cpu_series(S: pd.DataFrame, exclude=("client",)) -> pd.DataFrame:
    """Konteyner başına 1 sn'lik CPU (çekirdek): kümülatif ns farkı / zaman farkı."""
    rows = []
    for name, g in S.sort_values("t").groupby("container"):
        if any(e in name for e in exclude):
            continue
        t, ns = g["t"].to_numpy(), g["cpu_ns"].to_numpy(float)
        if len(t) < 2:
            continue
        cores = np.diff(ns) / np.diff(t) / 1e9
        rows.append(pd.DataFrame({"t": t[1:], "container": name, "cores": cores, "mem_mb": g["mem_mb"].to_numpy()[1:]}))
    return pd.concat(rows) if rows else pd.DataFrame(columns=["t", "container", "cores", "mem_mb"])


def role(name: str) -> str:
    for r in ("api", "worker-urgent", "worker-verify", "worker-dispatch", "beat", "redis-broker", "redis-cache"):
        if r in name:
            return r
    return "diger"


def cpu_window(C: pd.DataFrame, t0: float, t1: float) -> dict:
    w = C[(C["t"] > t0) & (C["t"] <= t1)]
    if not len(w):
        return {"cpu_cores_mean": np.nan, "cpu_cores_peak": np.nan, "mem_mb_max": np.nan}
    tot = w.groupby(w["t"].round(0))["cores"].sum()
    by_role = w.assign(role=w["container"].map(role)).groupby("role")["cores"].sum() / max(1, w["t"].round(0).nunique())
    mem = w.groupby(w["t"].round(0))["mem_mb"].sum()
    out = {"cpu_cores_mean": float(tot.mean()), "cpu_cores_peak": float(tot.max()),
           "cpu_core_seconds": float(tot.sum()), "mem_mb_max": float(mem.max())}
    out.update({f"cpu_{r}": float(v) for r, v in by_role.items()})
    return out


def run_records(root: Path):
    for rj in sorted(root.glob("*/*/*/run.json")):
        info = json.loads(rj.read_text())
        yield rj.parent, info


def summarize_run(d: Path, info: dict) -> tuple[dict, pd.DataFrame | None]:
    cond, system = info["cond"], info["cond"]["system"]
    cj = info.get("client") or {}
    R_all = pd.read_csv(d / "requests.csv.gz")
    n_err = int((R_all["http"] != 200).sum()) if "http" in R_all else 0
    # D11: istemci tarafı bağlantı hataları (http = -1; boşta kapanmış keep-alive bağlantısı) gecikmeye KARIŞMAZ
    R = add_times(R_all[R_all["http"] == 200] if "http" in R_all else R_all, system)
    S = pd.read_csv(d / "docker_stats.csv") if (d / "docker_stats.csv").exists() else pd.DataFrame()
    C = cpu_series(S) if len(S) else pd.DataFrame(columns=["t", "container", "cores", "mem_mb"])
    N = pd.read_csv(d / "snapshots.csv") if (d / "snapshots.csv").exists() else pd.DataFrame()
    t0, t_sent_end = cj.get("t0"), cj.get("t_sent_end")
    base = {"group": info["group"], "cond": cond["cond"], "system": system, "rep": info["rep"],
            "attempt": info["attempt"], "valid": info["valid"], "load_kind": cond["load"]["kind"],
            "users": cond["load"].get("users"), "cpuset": cond.get("cpuset", "0-5"),
            "host_external_cpu_mean": info.get("host_external_cpu_mean"), "peak_lateness_ms": info.get("peak_lateness_ms"),
            "treeshap_drift": info.get("treeshap_drift"), "n_http_errors": n_err, "n_requests_all": len(R_all),
            "http_error_share": n_err / max(1, len(R_all))}
    if cond["load"]["kind"] == "closed":
        w0, w1 = t0 + WARMUP_S, t_sent_end
        W = R[(R["t_send"] >= w0) & (R["t_send"] <= w1)]
        row = {**base, "window_s": w1 - w0, "n": len(W), "throughput_rps": len(W) / (w1 - w0),
               "served_share": float((W["stage0"] == "preliminary").mean()),
               **pct(W["first_ms"], "first_ms"), **pct(W["ready_ms"], "ready_ms"), **pct(W["own_true_ms"], "own_true_ms"),
               **pct(W.loc[W["stage0"] == "pending", "ready_ms"], "ready_pending_ms"),
               **pct(W.get("urgent_treeshap_ms", pd.Series(dtype=float)), "urgent_treeshap_ms"),
               **pct(W.get("inline_treeshap_ms", pd.Series(dtype=float)), "inline_treeshap_ms"),
               **cpu_window(C, w0, w1)}
        if len(N) and "urgent_depth" in N:
            n = N[(N["t"] >= w0) & (N["t"] <= w1)]
            row.update({"urgent_depth_max": n["urgent_depth"].max(), "urgent_depth_mean": n["urgent_depth"].mean()})
        return row, None
    # açık döngü: aşama başına + saniyelik zaman serisi
    rows = {}
    phases = [p[0] for p in cond["load"]["profile"]]
    start = 0.0
    bounds = {}
    for name, rate, secs in cond["load"]["profile"]:
        bounds[name] = (t0 + start, t0 + start + secs, rate)
        start += secs
    row = {**base, "profile": json.dumps(cond["load"]["profile"])}
    for ph in phases:
        a, b, rate = bounds[ph]
        P = R[R["phase"] == ph]
        row.update({f"{ph}_rate": rate, f"{ph}_n": len(P), f"{ph}_served_share": float((P["stage0"] == "preliminary").mean())})
        row.update(pct(P["first_ms"], f"{ph}_first_ms"))
        row.update(pct(P["ready_ms"], f"{ph}_ready_ms"))
        row.update(pct(P["own_true_ms"], f"{ph}_own_true_ms"))
        row.update({f"{ph}_{k}": v for k, v in cpu_window(C, a, b).items()})
    a_peak, b_peak, _ = bounds["tepe"]
    row.update({"tepe_extended_" + k: v for k, v in cpu_window(C, a_peak, b_peak + 10).items()})
    end_all = max(b for a, b, r in bounds.values())
    row.update({"all_" + k: v for k, v in cpu_window(C, t0, end_all + 60).items()})
    if len(N) and "urgent_depth" in N:
        n = N.sort_values("t")
        row["urgent_depth_max"] = n["urgent_depth"].max()
        row["pending_verify_max"] = n["pending_verify"].max() if "pending_verify" in n else np.nan
        after = n[n["t"] >= b_peak]
        drained = after[after["urgent_depth"] <= 5]
        row["drain_after_peak_s"] = float(drained["t"].iloc[0] - b_peak) if len(drained) else np.nan
        for k in ("aof_rewrite_in_progress", "total_forks"):
            if k in n:
                row[f"{k}_max"] = n[k].max() if k != "total_forks" else n[k].max() - n[k].min()
    if "verified_at" in R:
        v = R[R["stage0"] == "preliminary"]
        row.update(pct((v["verified_at"] - v["created_at"]), "verification_lag_s"))
        row["n_preliminary"] = len(v)
        row["n_verified"] = int(v["verified_at"].notna().sum())
    row.update(pct(R.loc[R["phase"] == "tepe", "urgent_treeshap_ms"] if "urgent_treeshap_ms" in R else [], "tepe_urgent_treeshap_ms"))
    # saniyelik zaman serisi
    R["sec"] = np.floor(R["t_send"] - t0).astype(int)
    ts = R.groupby("sec").agg(sent=("t_send", "size"), ready_p95=("ready_ms", lambda x: np.nanpercentile(x, 95)),
                              first_p95=("first_ms", lambda x: np.nanpercentile(x, 95)),
                              served=("stage0", lambda x: (x == "preliminary").mean())).reset_index()
    if len(C):
        Cc = C.assign(sec=np.floor(C["t"] - t0).astype(int), role=C["container"].map(role))
        cc = Cc.pivot_table(index="sec", columns="role", values="cores", aggfunc="sum").add_prefix("cpu_")
        cc["cpu_total"] = cc.sum(axis=1)
        ts = ts.merge(cc.reset_index(), on="sec", how="outer")
    if len(N) and "urgent_depth" in N:
        nn = N.assign(sec=np.floor(N["t"] - t0).astype(int)).groupby("sec")[
            [c for c in ("urgent_depth", "verify_depth", "pending_verify", "aof_rewrite_in_progress") if c in N]].max()
        ts = ts.merge(nn.reset_index(), on="sec", how="outer")
    ts = ts.sort_values("sec")
    for k in ("group", "cond", "system", "rep"):
        ts.insert(0, k, base[k])
    return row, ts


def main():
    from benchmark.report_style import step_dirs
    d = step_dirs("step22_karsilastirmalar/sistem")["data"]
    root = d / "raw"
    rows, series, runs = [], [], []
    latest = {}
    for rd, info in run_records(root):
        key = (info["group"], info["cond"]["cond"], info["rep"])
        runs.append({"group": key[0], "cond": key[1], "rep": key[2], "attempt": info["attempt"], "valid": info["valid"],
                     "host_external_cpu_mean": info.get("host_external_cpu_mean"),
                     "max_sample_gap_s": info.get("max_sample_gap_s"), "peak_lateness_ms": info.get("peak_lateness_ms"),
                     "treeshap_ms": info.get("treeshap_ms"), "treeshap_drift": info.get("treeshap_drift"),
                     "ok_background": info.get("ok_background"), "ok_lateness": info.get("ok_lateness"),
                     "ok_treeshap_drift": info.get("ok_treeshap_drift"), "n_requests": info.get("n_requests"),
                     "n_http_errors": info.get("n_http_errors"), "seconds": info.get("seconds")})
        if info["valid"] and (key not in latest or info["attempt"] > latest[key][1]["attempt"]):
            latest[key] = (rd, info)
    for key, (rd, info) in sorted(latest.items()):
        try:
            row, ts = summarize_run(rd, info)
        except Exception as e:                          # bozuk koşum özeti diğerlerini durdurmasın
            log.warning("%s özetlenemedi: %s", key, e)
            continue
        rows.append(row)
        if ts is not None:
            series.append(ts)
    S = pd.DataFrame(rows)
    out = []
    for g, sub in S.groupby("group") if len(S) else []:
        p = d / f"step22_load_{g}.csv"
        sub.dropna(axis=1, how="all").to_csv(p, index=False)
        out.append(p)
    if series:
        p = d / "step22_load_timeseries.csv.gz"
        pd.concat(series).to_csv(p, index=False, float_format="%.4g")
        out.append(p)
    p = d / "step22_load_runs.csv"
    pd.DataFrame(runs).to_csv(p, index=False)
    out.append(p)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for p in main():
        print(p)
