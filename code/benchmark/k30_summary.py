"""Adım 23 / K30 — ham koşumlardan (~/fastxai_raw.noindex/step23/k30/, git dışı) rapor verisi
(results/step23_uctan_uca/{tarama,tepe_vadi,dayaniklilik}/data, git'te).

    .venv/bin/python -m benchmark.k30_summary [sweep] [peaks] [endurance]

Tanımlar (adım 22–23 ile aynı; benchmark.e2e_summary):
  ilk yanıt       = t_first − sent_t
  açıklama hazır  = S1 ve ön açıklama sunulan: ilk yanıt; sunulamayan (pending): acil worker'ın sonucu yazdığı an − sent_t
  kendi açıklaması= S3'te ön açıklama sunulan: doğrulamanın bittiği an − sent_t; diğerleri: açıklama hazır
Yük taraması (K30 #3), yalnızca ölçüm aşaması (ısınma hariç):
  işlenen pay     = HTTP 200 alan ve açıklaması hazır olan isteklerin payı (zaman aşımı / hata / toplama süresinde
                    sonuçlanmayan = işlenmemiş)
  hazır işlem hızı= ölçüm penceresinde açıklaması hazır olan istek sayısı / pencere süresi
  dayanılan hız   = işlenen pay ≥ breakpoint.processed_share ve hazır p95 ≤ breakpoint.ready_p95_ms koşulunu sağlayan
                    ve altındaki bütün adımları da sağlayan en yüksek adım (tekrar başına; sistem için ortanca)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import load_config
from benchmark.e2e_compare import STEP23, load_dir23, raw_root, read_requests
from benchmark.e2e_summary import (band, cycles, docker_seconds, enrich, per_second, q, stall_scan_run, system_summary,
                                   windows30)
from benchmark.report_style import step_dirs

SYSTEMS = ("S3api4", "S2api4", "S1")
SAMPLE_EVERY = 20


def k30_root() -> Path:
    return raw_root() / "k30"


def _load(rd: Path):
    run = json.loads((rd / "run.json").read_text())
    cj = run.get("client") or json.loads((rd / "client.json").read_text())
    S = pd.read_csv(rd / "docker_stats.csv.gz") if (rd / "docker_stats.csv.gz").exists() else pd.DataFrame()
    H = pd.read_csv(rd / "host_cpu.csv") if (rd / "host_cpu.csv").exists() else pd.DataFrame()
    snaps = pd.read_csv(rd / "snapshots.csv") if (rd / "snapshots.csv").exists() else pd.DataFrame()
    Wv = pd.read_csv(rd / "windows_validity.csv") if (rd / "windows_validity.csv").exists() else pd.DataFrame()
    return run, cj, S, H, snaps, Wv


def _attempt(p: Path) -> int:
    return int(p.name.rsplit("_a", 1)[1])


def chosen(cands: list[Path]) -> Path | None:
    """Geçerli son deneme; yoksa son deneme (geçersiz olarak işaretlenir)."""
    cands = sorted([p for p in cands if (p / "run.json").exists()], key=_attempt)
    good = [p for p in cands if json.loads((p / "run.json").read_text()).get("valid")]
    return good[-1] if good else (cands[-1] if cands else None)


# ======================================================================== bütün denemeler + takılma taraması
def runs_table(config) -> list:
    rows = []
    for rj in sorted(k30_root().rglob("run.json")):
        r = json.loads(rj.read_text())
        rel = rj.parent.relative_to(k30_root())
        n_to = r.get("n_timeouts")
        if n_to is None and list(rj.parent.glob("requests_p*.csv.gz")):
            # tepe-vadi / dayanıklılık koşum kaydında yok: istek verisinden (http = −2, 60 sn zaman aşımı)
            n_to = int((read_requests(rj.parent)["http"] == -2).sum())
        rows.append({"group": rel.parts[0], "path": str(rel), "system": r.get("system"), "rate": r.get("rate"),
                     "rep": r.get("rep"), "attempt": r.get("attempt"), "valid": r.get("valid"), "rc": r.get("rc"),
                     "seconds": r.get("seconds"), "n_requests": r.get("n_requests"), "n_scheduled": r.get("n_scheduled"),
                     "n_http_errors": r.get("n_http_errors"), "n_timeouts": n_to,
                     "n_retried": r.get("n_retried"), "bad_window_share": r.get("bad_window_share"),
                     "host_external_cpu_mean": r.get("host_external_cpu_mean"),
                     "max_sample_gap_s": r.get("max_sample_gap_s"),
                     "idle_wait_s": (r.get("gate") or {}).get("waited_s"),
                     "drain_waited_s": (r.get("drain") or {}).get("waited_s"),
                     "drained": (r.get("drain") or {}).get("drained")})
    out = step_dirs(STEP23)["data"]
    p = out / "step23_k30_runs.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    paths = [p]
    for name in ("k30_calibration.json", "k30_plan.json"):     # plan() da yazar; burada güncel kopya
        src = load_dir23(config) / name
        if src.exists():
            dst = out / f"step23_{name}"
            dst.write_text(src.read_text())
            paths.append(dst)
    return paths


def stall_scan(config) -> list:
    rows = []
    for grp in ("tepe_vadi", "dayaniklilik"):
        for rj in sorted((k30_root() / grp).rglob("run.json")):
            r = stall_scan_run(rj.parent)
            if r:
                rows.append({"path": str(rj.parent.relative_to(k30_root())), **r})
    if not rows:
        return []
    p = step_dirs(STEP23)["data"] / "step23_k30_stall_scan.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return [p]


# ======================================================================== yük taraması
def calibration_rows(config) -> list:
    """Kapasite kalibrasyonu (kapalı döngü) ve istemci tavanı: plan dosyasıyla birlikte rapor tablosu için."""
    f = load_dir23(config) / "k30_calibration.json"
    if not f.exists():
        return []
    cal = json.loads(f.read_text())
    rows = [{"kind": "kapasite", "system": v["system"], "rep": v["rep"], "value": v["req_per_s"],
             "served_share": v.get("served_share"), "valid": v["valid"]} for v in cal.get("capacity", {}).values()]
    for procs, b in (cal.get("client") or {}).get("by_procs", {}).items():
        for r in b["rows"]:
            rows.append({"kind": "istemci", "system": f"p{procs}", "rep": None, "value": r["rate"],
                         "lateness_mean_ms": r["lateness_mean_ms"], "lateness_p95_ms": r["lateness_p95_ms"],
                         "sent_per_s": r["sent_per_s"], "valid": r["valid"]})
    return rows


def sweep_level(rd: Path, thr: float, delta: float) -> tuple[dict, pd.DataFrame]:
    run, cj, S, H, snaps, Wv = _load(rd)
    prof, t0 = cj["profile"], cj["t0"]
    warm, dur = float(prof.get("warmup", 0)), float(prof["duration"])
    R = enrich(read_requests(rd), t0, thr, delta, procs=int(cj.get("procs", 2)))
    M = R[R["phase"] == "olcum"]
    ok = M["http"] == 200
    t_a, t_b = t0 + warm, t0 + dur
    ready_at = M["sent_t"] + M["ready_ms"] / 1e3
    processed = ok & M["ready_ms"].notna()
    d = {"system": run.get("system"), "rep": run.get("rep"), "rate": run.get("rate"), "attempt": run.get("attempt"),
         "valid": run.get("valid"), "n": len(M), "sent_per_s": len(M) / (dur - warm),
         "processed_share": float(processed.mean()) if len(M) else np.nan,
         "ready_per_s": float(((ready_at >= t_a) & (ready_at <= t_b)).sum() / (dur - warm)),
         "n_http_errors": int((~ok).sum()), "n_timeouts": int((M["http"] == -2).sum()),
         "n_retried": int(M["retried"].fillna(0).sum()), "served_share": float(M["served"].mean()),
         "lateness_mean_ms": float(((M["sent_t"] - M["sched_t"]) * 1e3).clip(lower=0).mean()),
         "bad_window_share": run.get("bad_window_share"), "host_external_cpu_mean": run.get("host_external_cpu_mean")}
    for col, name in (("first_ms", "first"), ("ready_ms", "ready"), ("own_ms", "own")):
        for p in (50, 95, 99):
            d[f"{name}_p{p}"] = q(M.loc[ok, col], p)
    # işlenmeyen = sonsuz; enterpolasyonsuz yüzdelik (inf − inf = NaN olmasın)
    allr = M["ready_ms"].where(processed, np.inf).to_numpy()
    d["ready_p95_all_ms"] = float(np.percentile(allr, 95, method="higher")) if len(allr) else np.nan
    ver = M[M["need"] == "verification"]
    d["verified_share"] = float((ver["resolved"] == 1).mean()) if len(ver) else np.nan
    d["discrepancy_rate"] = float(ver["top1_changed"].mean()) if len(ver) else np.nan
    pend = M[M["pending"] & ok]
    d["urgent_treeshap_ms"] = float(pend["urgent_treeshap_ms"].mean()) if len(pend) else np.nan
    d["urgent_queue_wait_p95_ms"] = q(pend["urgent_queue_wait_ms"], 95) if len(pend) else np.nan
    D = docker_seconds(S, t0)
    sec = per_second(R, snaps, D, H, t0)
    win = sec[(sec["sec"] >= warm) & (sec["sec"] < dur)]
    if "cpu_total" in win:
        d["cpu_cores_mean"] = float(win["cpu_total"].mean())
        # işlenen istek başına (aşırı yükte reddedilen istekler paydayı şişirmesin)
        d["cpu_ms_per_request"] = float(win["cpu_total"].sum() * 1e3 / max(1, int(processed.sum())))
        for g in ("api", "urgent", "verify", "broker"):
            if f"cpu_{g}" in win:
                d[f"cpu_{g}_cores"] = float(win[f"cpu_{g}"].mean())
    for c in ("urgent_depth", "pending_verify", "broker_used_mb", "mem_total"):
        if c in sec:
            d[f"{c}_max"] = float(sec[c].max())
    d["drain_waited_s"] = (run.get("drain") or {}).get("waited_s")
    d["drained"] = (run.get("drain") or {}).get("drained")
    keep = [c for c in ("sec", "sent", "errors", "served", "pending", "first_p95", "ready_p95", "urgent_depth",
                        "pending_verify", "broker_used_mb", "cpu_total", "cpu_api", "cpu_urgent", "cpu_verify",
                        "host_external_cpu") if c in sec]
    return d, sec[keep].assign(system=d["system"], rep=d["rep"], rate=d["rate"])


def breakpoints(L: pd.DataFrame, config) -> pd.DataFrame:
    bp = config.benchmark.k30
    rows = []
    for (s, rep), g in L.sort_values("rate").groupby(["system", "rep"]):
        passed = (g["processed_share"] >= bp.breakpoint_processed_share) & (g["ready_p95_all_ms"] <= bp.breakpoint_ready_p95_ms)
        # D15: dayanılan adım hem ölçütü sağlamalı hem geçerli olmalı. Geçersiz bir adım "kırıldı" sayılabilir: aşırı
        # yükte istemci gecikmesi gönderilen yükü düşürür, sistem buna rağmen sağlayamadıysa sonuç temkinli yönde.
        last, first_fail, fail_valid, fail_why = None, None, None, None
        for rate, good, valid in zip(g["rate"], passed, g["valid"]):
            if good and valid:
                last = rate
                continue
            first_fail, fail_valid = rate, bool(valid)
            fail_why = "ölçüt" if not good else "geçersiz (ölçüt sağlandı ama koşum geçersiz)"
            break
        rows.append({"system": s, "rep": rep, "sustained_rate": last, "first_failing_rate": first_fail,
                     "first_failing_valid": fail_valid, "first_failing_reason": fail_why,
                     "n_invalid_levels": int((~g["valid"].astype(bool)).sum()),
                     "max_ready_per_s": float(g.loc[g["valid"].astype(bool), "ready_per_s"].max())})
    B = pd.DataFrame(rows)
    med = B.groupby("system").agg(sustained_rate=("sustained_rate", "median"),
                                  sustained_min=("sustained_rate", "min"), sustained_max=("sustained_rate", "max"),
                                  max_ready_per_s=("max_ready_per_s", "median")).reset_index().assign(rep="ortanca")
    return pd.concat([B, med], ignore_index=True)


def summarize_sweep(config) -> list:
    base = k30_root() / "tarama"
    if not base.exists():
        return []
    thr, delta, _ = band(config)
    rows, secs = [], []
    for sysdir in sorted(base.iterdir()):
        for repdir in sorted(sysdir.glob("rep*")):
            levels = {}
            for rd in repdir.glob("L*_a*"):
                levels.setdefault(rd.name.split("_a")[0], []).append(rd)
            for _, cands in sorted(levels.items(), key=lambda kv: int(kv[0][1:])):
                rd = chosen(cands)
                if rd is None or not list(rd.glob("requests_p*.csv.gz")):
                    continue
                d, sec = sweep_level(rd, thr, delta)
                d["n_attempts"] = len(cands)
                rows.append(d)
                secs.append(sec)
                print(f"tarama {d['system']} r{d['rep']} {d['rate']}/sn: işlenen %{d['processed_share'] * 100:.1f}, "
                      f"hazır p95 {d['ready_p95_all_ms']:.0f} ms, hazır {d['ready_per_s']:.0f}/sn", flush=True)
    if not rows:
        return []
    out = step_dirs(f"{STEP23}/tarama")["data"]
    L = pd.DataFrame(rows)
    paths = [out / "step23_sweep_levels.csv", out / "step23_sweep_breakpoints.csv", out / "step23_sweep_seconds.csv.gz"]
    L.to_csv(paths[0], index=False, float_format="%.5f")
    breakpoints(L, config).to_csv(paths[1], index=False, float_format="%.3f")
    pd.concat(secs, ignore_index=True).to_csv(paths[2], index=False, float_format="%.4f")
    return paths


# ======================================================================== tepe-vadi ve dayanıklılık (döngülü profiller)
def recovery(sec: pd.DataFrame, prof: dict) -> list:
    """Her tepenin bitişinden sonra: acil kuyruğun boşalması ve (S3) bekleyen doğrulamaların tepe öncesine dönmesi."""
    pre, w, post = prof["cycle"]
    L = pre + w + post
    out = []
    s = sec.set_index("sec")
    for c in range(prof["n_cycles"]):
        end, nxt = c * L + pre + w, (c + 1) * L
        seg = s.loc[end:nxt]
        row = {"cycle": c}
        for col, name in (("urgent_depth", "urgent"), ("pending_verify", "verify")):
            if col not in s or not seg[col].notna().any():
                continue
            base_v = s.loc[c * L: c * L + pre, col].median()
            back = seg.index[(seg[col] <= max(base_v, 0) + 5)]
            row[f"{name}_recovery_s"] = float(back[0] - end) if len(back) else np.nan
            row[f"{name}_max"] = float(s.loc[c * L + pre: end, col].max())
        out.append(row)
    return out


def summarize_cyclic(config, group: str, sub: str) -> list:
    """group: tepe_vadi (koşul = <ad>/<sistem>, 3 tekrar) | dayaniklilik (koşul = <sistem>, 1 tekrar)."""
    base = k30_root() / group
    if not base.exists():
        return []
    thr, delta, _ = band(config)
    summ, secs, wins, cycs, recs, samples = [], [], [], [], [], []
    for cond_dir in sorted(p for p in base.rglob("*") if p.is_dir() and any(p.glob("rep*_a*"))):
        cond = str(cond_dir.relative_to(base))
        reps = sorted({p.name.split("_a")[0] for p in cond_dir.glob("rep*_a*")})
        for rep in reps:
            rd = chosen(list(cond_dir.glob(f"{rep}_a*")))
            if rd is None or not list(rd.glob("requests_p*.csv.gz")):
                continue
            run, cj, S, H, snaps, Wv = _load(rd)
            prof, t0 = cj["profile"], cj["t0"]
            system = run["system"]
            name = cond.split("/")[0] if "/" in cond else "s1_ustu"
            R = enrich(read_requests(rd), t0, thr, delta, procs=int(cj.get("procs", 2)))
            D = docker_seconds(S, t0)
            sec = per_second(R, snaps, D, H, t0)
            sec = sec[sec["sec"] >= 0]
            C = cycles(R, sec, sum(prof["cycle"]))
            sm = system_summary(system, R, sec, C, run, prof)
            sm.update({"profile": name, "rep": int(rep[3:]), "n_timeouts": int((R["http"] == -2).sum()),
                       "run_dir": str(rd.relative_to(k30_root()))})
            summ.append(sm)
            tag = {"system": system, "profile": name, "rep": int(rep[3:])}
            for r in recovery(sec, prof):
                recs.append({**tag, **r})
            secs.append(sec.assign(**tag))
            cycs.append(C.assign(**tag))
            if group == "dayaniklilik":
                wins.append(windows30(R, sec, Wv).assign(**tag))
                cols = ["i_global", "cycle", "phase", "t_rel", "http", "stage0", "near", "first_ms", "ready_ms", "own_ms",
                        "urgent_treeshap_ms", "top1_changed", "resolved"]
                samples.append(R[R["i_global"] % SAMPLE_EVERY == 0][cols].assign(**tag))
            print(f"{group} {cond} {rep}: tepe ilk yanıt p99 {sm['first_peak_p99']:.1f} ms, hazır p99 "
                  f"{sm['ready_peak_p99']:.0f} ms, hata {sm['n_http_errors']}", flush=True)
    if not summ:
        return []
    out = step_dirs(f"{STEP23}/{sub}")["data"]
    paths = []
    pre = f"step23_{sub}"
    for fname, lst, ff in ((f"{pre}_summary.csv", summ, "%.5f"), (f"{pre}_recovery.csv", recs, "%.2f"),
                           (f"{pre}_cycles.csv", cycs, "%.4f"), (f"{pre}_seconds.csv.gz", secs, "%.4f"),
                           (f"{pre}_windows30.csv", wins, "%.4f"), (f"{pre}_requests_sample.csv.gz", samples, "%.4f")):
        if not lst:
            continue
        p = out / fname
        (pd.DataFrame(lst) if isinstance(lst[0], dict) else pd.concat(lst, ignore_index=True)).to_csv(
            p, index=False, float_format=ff)
        paths.append(p)
    return paths


if __name__ == "__main__":
    cfg = load_config()
    what = sys.argv[1:] or ["sweep", "peaks", "endurance"]
    paths = runs_table(cfg) + stall_scan(cfg)
    if "sweep" in what:
        paths += summarize_sweep(cfg)
        cal = calibration_rows(cfg)
        if cal:
            p = step_dirs(STEP23)["data"] / "step23_k30_calibration_rows.csv"
            pd.DataFrame(cal).to_csv(p, index=False, float_format="%.3f")
            paths.append(p)
    if "peaks" in what:
        paths += summarize_cyclic(cfg, "tepe_vadi", "tepe_vadi")
    if "endurance" in what:
        paths += summarize_cyclic(cfg, "dayaniklilik", "dayaniklilik")
    for p in paths:
        print(p)
