"""Adım 18 — C++ KD-Tree motorunun ölçümü: parite, derleme bayrağı, ilk hız ölçümü, çevrimdışı uyum.

Çalıştırma (Redis/worker gerekmez; ~10 dk; ölçüm sırasında makine kullanılmamalı):
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.cpp_check
    .venv/bin/python -m benchmark.cpp_check quick         # kısa deneme (rapor verisine yazmaz)

Deneyler (kullanıcı onayı, adım 18 planı):
  1) Parite: gerçek indeks (centroid'ler, iki ağaç), val + test sorgularının HEPSİ modelin kararına göre kendi
     ağacına yönlendirilir. Motorlar: kaba kuvvet (oracle), scipy, C++, saf Python. İndeks ve kareli mesafe bit
     düzeyinde karşılaştırılır.
  2) Derleme bayrağı: modül -ffp-contract=off (sistem) / derleyici varsayılanı / fast ile derlenir (deney
     modülleri ayrı klasörde, ayrı süreçte yüklenir); test sorgularında oracle ile parite.
  3) İlk hız ölçümü (tam üç yönlü karşılaştırma adım 19'da): tekil sorgu (nearest; API'nin yolu) her motor için,
     toplu sorgu (nearest_batch; çevrimdışı yol) C++ ve scipy için. Sorgu başına süre perf_counter_ns ile;
     motorlar turlar hâlinde dönüşümlü (ABC, CBA …) koşulur. Her turdan önce adım 17'deki arka plan kapısı
     (soğuma + boşta CPU); koşum sırasında bizim dışımızdaki CPU kaydedilir. Kurulum süresi ve bellek.
  4) Çevrimdışı değerlendirme (adım 13) C++ motoruyla yeniden koşulur; results_offline_test.csv ile satır satır
     (karar, centroid, hit, served, metrikler) karşılaştırılır.

Çıktılar (yalnızca VERİ; görseller benchmark.generate_reports step18 ile, betik sonunda çağrılır):
  results/step18_cpp_kdtree/data/ step18_parity.csv.gz, step18_fp_contract.csv, step18_latency.csv.gz,
  step18_build_memory.csv, step18_offline_parity.csv, step18_cpp.json (özet + koşullar)
"""
import gc
import json
import logging
import math
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import load_config
from benchmark.report_style import git_info

log = logging.getLogger(__name__)
STEP_SLUG = "step18_cpp_kdtree"
ENGINES_SINGLE = ["cpp_custom", "scipy", "python_pure"]
ENGINES_BATCH = ["cpp_custom", "scipy"]
FP_VARIANTS = ["off", "default", "fast"]
FULL = {"latency_queries": 5000, "latency_queries_pure": 1000, "rounds": 4, "warmup": 300,
        "batch_reps": 15, "build_reps": 5, "memory_copies": 10, "parity_pure_max": None}
QUICK = {"latency_queries": 500, "latency_queries_pure": 100, "rounds": 2, "warmup": 50,
         "batch_reps": 3, "build_reps": 2, "memory_copies": 2, "parity_pure_max": 2000}
COOLDOWN_SECONDS, BG_IDLE_MAX, BG_IDLE_SECONDS, BG_WAIT_MAX = 20, 15.0, 5, 180   # adım 17 deseni
SNAPSHOT_SECONDS = 0.25
SEED = 42


# ------------------------------------------------------------------ veri
def load_queries(config):
    """val + test X_index, modelin kararına göre ağaç; indeks (centroid'ler)."""
    from app.core.router import load_index
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    trees, meta = load_index(config, model.version)
    Q = {}
    for split in ("val", "test"):
        rej = model.predict_proba(matrices[split][1]) >= threshold
        for kind, mask in (("accept", ~rej), ("reject", rej)):
            Q[(split, kind)] = np.ascontiguousarray(X_index[split][mask], dtype=np.float32)
    return model.version, trees, meta, Q


def engines_for(points, leaf, names):
    from app.core.kdtree_python import make_engine
    return {n: make_engine(n, points, leaf) for n in names}


# ------------------------------------------------------------------ 1) parite
def parity(config, trees, meta, Q, pure_max) -> pd.DataFrame:
    from app.core.kdtree_python import BruteForceEngine
    leaf, rows = config.kdtree.leaf_size, []
    for (split, kind), X in Q.items():
        C = trees[kind].centroids
        thr = config.threshold_squared(kind, meta["d"])
        eps = config.kdtree.epsilon
        eng = engines_for(C, leaf, ["cpp_custom", "scipy", "python_pure"])
        oracle = BruteForceEngine(C)
        out = {"split": split, "tree": kind, "q": np.arange(len(X))}
        for name in ("cpp_custom", "scipy"):
            i, s = eng[name].nearest_batch(X, thr, eps)
            out[f"{name}_idx"], out[f"{name}_sq"] = i, s
        n_pure = len(X) if pure_max is None else min(pure_max, len(X))
        pi = np.full(len(X), -2, np.int64)
        ps = np.full(len(X), np.nan)
        oi = np.empty(len(X), np.int64)
        osq = np.empty(len(X))
        t0 = time.time()
        for r in range(len(X)):
            oi[r], osq[r] = oracle.nearest(X[r], thr, eps)
            if r < n_pure:
                pi[r], ps[r] = eng["python_pure"].nearest(X[r], thr, eps)
        log.info("parite %s/%s: %d sorgu, %.0f sn", split, kind, len(X), time.time() - t0)
        out.update({"oracle_idx": oi, "oracle_sq": osq, "python_pure_idx": pi, "python_pure_sq": ps})
        rows.append(pd.DataFrame(out))
    return pd.concat(rows, ignore_index=True)


def parity_summary(P: pd.DataFrame) -> dict:
    out = {}
    for (split, kind), g in P.groupby(["split", "tree"], sort=False):
        d = {"n": int(len(g)), "hit_rate": round(float((g.oracle_idx != -1).mean()), 4)}
        for e in ("cpp_custom", "scipy", "python_pure"):
            m = g[g[f"{e}_idx"] != -2]                        # saf Python: ölçülen alt küme
            same_idx = m[f"{e}_idx"].to_numpy() == m.oracle_idx.to_numpy()
            a, b = m[f"{e}_sq"].to_numpy(), m.oracle_sq.to_numpy()
            same_sq = (a == b) | (np.isinf(a) & np.isinf(b))
            d[e] = {"n": int(len(m)), "idx_equal": int(same_idx.sum()), "sq_bitwise_equal": int(same_sq.sum())}
        out[f"{split}/{kind}"] = d
    return out


# ------------------------------------------------------------------ 2) derleme bayrağı
def fp_contract(config, trees, meta, Q, work: Path) -> pd.DataFrame:
    """Her bayrak için deney modülü ayrı klasörde derlenir, ayrı süreçte yüklenir (aynı adlı iki uzantı bir
    süreçte yüklenemez). Sorgular test kümesi; oracle bu süreçte."""
    from app.core import build_cpp
    from app.core.kdtree_python import BruteForceEngine
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in ("accept", "reject"):
        C, X = trees[kind].centroids, Q[("test", kind)]
        thr = config.threshold_squared(kind, meta["d"])
        oracle = BruteForceEngine(C)
        res = [oracle.nearest(x, thr) for x in X]
        oi, osq = np.array([r[0] for r in res]), np.array([r[1] for r in res])
        np.savez(work / f"in_{kind}.npz", C=C, X=X, thr=thr, leaf=config.kdtree.leaf_size)
        for v in FP_VARIANTS:
            so = work / f"_kdtree_cpp_{v}.so"
            if not so.exists():
                build_cpp.build(quiet=True, fp_contract=v, build_dir=work / f"build_{v}", target=so)
            script = ("import importlib.util,sys,numpy as np\n"
                      f"s=importlib.util.spec_from_file_location('_kdtree_cpp',{str(so)!r});m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
                      f"z=np.load({str(work / f'in_{kind}.npz')!r});t=m.KDTree(z['C'],int(z['leaf']))\n"
                      "i,q=t.nearest_batch(z['X'],float(z['thr']),0.0)\n"
                      f"np.savez({str(work / f'out_{kind}_{v}.npz')!r},i=i,q=q,flags=m.build_flags)\n")
            subprocess.run([sys.executable, "-c", script], check=True, cwd=Path(__file__).resolve().parents[1])
            z = np.load(work / f"out_{kind}_{v}.npz")
            i, q = z["i"], z["q"]
            both_inf = np.isinf(q) & np.isinf(osq)
            diff = np.where(both_inf, 0.0, np.abs(np.where(np.isinf(q) | np.isinf(osq), np.nan, q - osq)))
            rows.append({"variant": v, "flags": str(z["flags"]), "tree": kind, "n": int(len(X)),
                         "idx_mismatch": int((i != oi).sum()),
                         "sq_mismatch": int(((q != osq) & ~both_inf).sum()),
                         "hit_mismatch": int(((i == -1) != (oi == -1)).sum()),
                         "max_abs_diff": float(np.nanmax(diff)) if len(diff) else 0.0})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 3) hız
class CpuSampler(threading.Thread):
    """Anlık görüntüler: yalnızca uyku/duraklama denetimi (zaman boşluğu) için; CPU payı tur başı/sonu farkından."""

    def __init__(self):
        import psutil
        super().__init__(daemon=True)
        self.psutil, self.proc, self.rows, self.stop_ev = psutil, psutil.Process(), [], threading.Event()
        self.proc.cpu_percent(None)
        psutil.cpu_percent(None)

    def run(self):
        while not self.stop_ev.wait(SNAPSHOT_SECONDS):
            tot, own = self.psutil.cpu_percent(None), self.proc.cpu_percent(None)
            self.rows.append({"t": time.time(), "cpu_total": tot, "cpu_own": own,
                              "cpu_other": tot - own / self.psutil.cpu_count()})


def _busy_seconds() -> float:
    import psutil
    t = psutil.cpu_times()
    return t.user + t.system + getattr(t, "nice", 0.0)


def _own_seconds() -> float:
    import psutil
    t = psutil.Process().cpu_times()
    return t.user + t.system


def idle_gate() -> dict:
    from benchmark import dispatch_check as dc
    old = dc.COOLDOWN_SECONDS
    dc.COOLDOWN_SECONDS = COOLDOWN_SECONDS
    try:
        return dc.idle_gate()
    finally:
        dc.COOLDOWN_SECONDS = old


def latency(config, trees, meta, Q, prm) -> tuple[pd.DataFrame, list]:
    leaf, eps = config.kdtree.leaf_size, config.kdtree.epsilon
    rng = np.random.default_rng(SEED)
    rows, rounds_meta = [], []
    built = {k: engines_for(trees[k].centroids, leaf, ENGINES_SINGLE) for k in ("accept", "reject")}
    picks = {k: rng.choice(len(Q[("test", k)]), min(prm["latency_queries"], len(Q[("test", k)])), replace=False)
             for k in ("accept", "reject")}
    for rnd in range(prm["rounds"]):
        order = ENGINES_SINGLE if rnd % 2 == 0 else ENGINES_SINGLE[::-1]
        gate = idle_gate()
        sampler = CpuSampler()
        sampler.start()
        t_start = time.time()
        sys0, own0 = _busy_seconds(), _own_seconds()
        for kind in ("accept", "reject"):
            X = Q[("test", kind)][picks[kind]]
            thr = config.threshold_squared(kind, meta["d"])
            for name in order:
                eng = built[kind][name]
                n = prm["latency_queries_pure"] if name == "python_pure" else len(X)
                for q in X[:prm["warmup"]]:                     # ısınma (ölçüme girmez)
                    eng.nearest(q, thr, eps)
                gc.disable()
                for j in range(n):
                    q = X[j]
                    t0 = time.perf_counter_ns()
                    eng.nearest(q, thr, eps)
                    rows.append((rnd, kind, name, "single", j, time.perf_counter_ns() - t0, 1))
                gc.enable()
            for name in (ENGINES_BATCH if rnd % 2 == 0 else ENGINES_BATCH[::-1]):
                eng = built[kind][name]
                eng.nearest_batch(X[:prm["warmup"]], thr, eps)
                for rep in range(prm["batch_reps"]):
                    t0 = time.perf_counter_ns()
                    eng.nearest_batch(X, thr, eps)
                    rows.append((rnd, kind, name, "batch", rep, time.perf_counter_ns() - t0, len(X)))
        wall = time.time() - t_start
        sys_busy, own = _busy_seconds() - sys0, _own_seconds() - own0
        sampler.stop_ev.set()
        sampler.join()
        S = pd.DataFrame(sampler.rows)
        ncpu = os.cpu_count()
        # bizim dışımızdaki CPU (sistemin %'si): (sistemin meşgul süresi − bu sürecin CPU süresi) / (süre × çekirdek)
        rounds_meta.append({"round": rnd, "order": order, "idle_gate": gate, "seconds": round(wall, 1),
                            "own_cpu_percent_of_core": round(100 * own / wall, 1),
                            "other_cpu_percent": round(100 * max(sys_busy - own, 0.0) / (wall * ncpu), 1),
                            "max_snapshot_gap_s": round(float(S.t.diff().max()), 2) if len(S) > 1 else None})
        log.info("tur %d: %s", rnd, rounds_meta[-1])
    L = pd.DataFrame(rows, columns=["round", "tree", "engine", "mode", "rep", "ns", "n_queries"])
    return L, rounds_meta


def build_memory(config, trees, prm) -> pd.DataFrame:
    """Kurulum süresi (tekrarlı) ve bellek. Bellek: her motor için ayrı süreçte K kopya kurulur, RSS artışı / K
    (C++ için ayrıca ağacın kendi bayt sayısı)."""
    from app.core.kdtree_python import make_engine
    leaf, rows = config.kdtree.leaf_size, []
    for kind in ("accept", "reject"):
        C = trees[kind].centroids
        for name in ENGINES_SINGLE:
            for rep in range(prm["build_reps"] if name != "python_pure" else max(2, prm["build_reps"] // 2)):
                gc.collect()
                t0 = time.perf_counter()
                e = make_engine(name, C, leaf)
                rows.append({"tree": kind, "engine": name, "metric": "build_seconds", "rep": rep,
                             "value": time.perf_counter() - t0})
                if name == "cpp_custom" and rep == 0:
                    rows += [{"tree": kind, "engine": name, "metric": m, "rep": 0, "value": float(getattr(e, m))}
                             for m in ("memory_bytes", "node_count", "max_depth")]
                del e
    np.savez(Path(os.environ.get("TMPDIR", "/tmp")) / "fastxai_step18_centroids.npz",
             accept=trees["accept"].centroids, reject=trees["reject"].centroids)
    for kind in ("accept", "reject"):
        for name in ENGINES_SINGLE:
            k = prm["memory_copies"]
            script = ("import gc,os,sys,psutil,numpy as np\n"
                      "from app.core.kdtree_python import make_engine\n"
                      f"C=np.load({str(Path(os.environ.get('TMPDIR', '/tmp')) / 'fastxai_step18_centroids.npz')!r})[{kind!r}]\n"
                      f"make_engine({name!r},C[:100],{leaf});gc.collect();p=psutil.Process();r0=p.memory_info().rss\n"
                      f"keep=[make_engine({name!r},C,{leaf}) for _ in range({k})];gc.collect()\n"
                      f"print((p.memory_info().rss-r0)/{k})\n")
            out = subprocess.run([sys.executable, "-c", script], check=True, capture_output=True, text=True,
                                 cwd=Path(__file__).resolve().parents[1]).stdout.strip().splitlines()[-1]
            rows.append({"tree": kind, "engine": name, "metric": "rss_bytes_per_tree", "rep": 0, "value": float(out)})
    return pd.DataFrame(rows)


def latency_summary(L: pd.DataFrame) -> dict:
    out = {}
    for (kind, name, mode), g in L.groupby(["tree", "engine", "mode"], sort=False):
        us = g.ns.to_numpy() / 1e3 / g.n_queries.to_numpy()          # sorgu başına µs
        p50, p95, p99 = np.percentile(us, [50, 95, 99])
        out[f"{kind}/{name}/{mode}"] = {"n": int(len(us)), "p50_us": round(p50, 3), "p95_us": round(p95, 3),
                                         "p99_us": round(p99, 3), "mean_us": round(float(us.mean()), 3),
                                         "round_p50_us": [round(float(np.median(x.ns / 1e3 / x.n_queries)), 3)
                                                          for _, x in g.groupby("round")]}
    return out


# ------------------------------------------------------------------ 4) çevrimdışı uyum
def offline_parity(config) -> tuple[pd.DataFrame, dict]:
    """Adım 13'ün çevrimdışı değerlendirmesi AYNI süreçte scipy ve C++ motoruyla koşulur, satır satır
    karşılaştırılır. Kayıtlı results_offline_test.csv ile de karşılaştırılır. Dosya float_precision="round_trip" ile
    okunur: pandas'ın varsayılan hızlı ayrıştırıcısı kayan noktalı değerleri son hanede 1 birim (≤ 1,1·10⁻¹⁶) yanlış
    okuyabiliyor; ilk tam ölçümde kosinüs/RMSE/göreli mesafe "farkları"nın tamamı buydu (adım 18 bulgusu)."""
    from benchmark.offline_eval import run
    ref = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv", float_precision="round_trip")
    out = {}
    for eng in ("scipy", "cpp_custom"):
        cfg = load_config()
        cfg.engine.selected = eng
        _, out[eng] = run(cfg, "test")
    cols = ["SK_ID_CURR", "decision", "tree_kind", "is_hit", "is_served", "centroid_id", "squared_dist_rel",
            "top1_match", "top3_overlap", "cosine", "kendall_tau", "rmse"]
    for df in (out["scipy"], out["cpp_custom"], ref):
        df["squared_dist_rel"] = df["rel_distance"]
    rows = []
    summ = {"n": int(len(ref)), "served_rate": {k: round(float(v.is_served.mean()), 4) for k, v in
                                                 (("cpp_custom", out["cpp_custom"]), ("scipy", out["scipy"]), ("step13_file", ref))}}
    for c in cols:
        for pair, (x, y) in (("cpp_vs_scipy_same_process", (out["cpp_custom"], out["scipy"])),
                             ("cpp_vs_step13_file", (out["cpp_custom"], ref))):
            a, b = x[c].to_numpy(), y[c].to_numpy()
            if a.dtype.kind == "f" or b.dtype.kind == "f":
                a, b = a.astype(float), b.astype(float)
                both_nan = np.isnan(a) & np.isnan(b)
                eq = (a == b) | both_nan
                with np.errstate(invalid="ignore"):
                    diff = np.abs(np.where(both_nan, 0.0, a - b))
                max_diff = float(np.nanmax(diff)) if len(diff) else 0.0
            else:
                eq, max_diff = a.astype(str) == b.astype(str), None
            rows.append({"comparison": pair, "column": c, "n": int(len(eq)), "equal": int(eq.sum()),
                         "different": int((~eq).sum()), "max_abs_diff": max_diff})
    return pd.DataFrame(rows), summ


# ------------------------------------------------------------------ ana akış
def main(quick: bool = False) -> dict:
    from app.core.kdtree_cpp import build_info
    from benchmark.report_style import step_dirs
    prm = QUICK if quick else FULL
    config = load_config()
    version, trees, meta, Q = load_queries(config)
    log.info("sorgular: %s", {f"{s}/{k}": len(x) for (s, k), x in Q.items()})
    work = config.path("artifacts_dir") / "reports" / "step18_fp_contract_build"
    log.info("1) parite")
    P = parity(config, trees, meta, Q, prm["parity_pure_max"])
    log.info("2) derleme bayrağı")
    F = fp_contract(config, trees, meta, Q, work)
    log.info("3) hız")
    L, rounds = latency(config, trees, meta, Q, prm)
    B = build_memory(config, trees, prm)
    log.info("4) çevrimdışı uyum")
    O, osumm = offline_parity(config)
    commit, dirty = git_info()
    import scipy
    report = {
        "conditions": {
            "machine": f"{platform.machine()} / {platform.system()} (Apple M1, 8 GB)", "date": time.strftime("%Y-%m-%d %H:%M"),
            "quick": quick, "params": prm, "model_version": version, "d": meta["d"],
            "n_centroids": {k: int(len(trees[k].centroids)) for k in ("accept", "reject")},
            "threshold_squared": {k: config.threshold_squared(k, meta["d"]) for k in ("accept", "reject")},
            "epsilon": config.kdtree.epsilon, "leaf_size": config.kdtree.leaf_size,
            "n_queries": {f"{s}/{k}": int(len(x)) for (s, k), x in Q.items()},
            "cpp": build_info(), "scipy_version": scipy.__version__, "numpy_version": np.__version__,
            "python": platform.python_version(), "timing": "perf_counter_ns, tek iş parçacığı, gc kapalı (tekil), "
            "motorlar dönüşümlü turlar; her turdan önce soğuma + boşta CPU kapısı",
            "background_control": {"cooldown_s": COOLDOWN_SECONDS, "idle_max_percent": BG_IDLE_MAX,
                                   "idle_seconds": BG_IDLE_SECONDS},
            "sleep_prevention": "caffeinate -dimu" if os.environ.get("FASTXAI_CAFFEINATED") else None,
            "rounds": rounds, "git_commit": commit, "git_uncommitted_changes": dirty},
        "parity": parity_summary(P),
        "fp_contract": F.to_dict(orient="records"),
        "latency": latency_summary(L),
        "build_memory": B.groupby(["tree", "engine", "metric"]).value.median().round(6).reset_index().to_dict(orient="records"),
        "offline_parity": osumm,
    }
    if quick:
        d = config.path("artifacts_dir") / "reports" / "step18_quick"
        d.mkdir(parents=True, exist_ok=True)
    else:
        d = step_dirs(STEP_SLUG)["data"]
    P.to_csv(d / "step18_parity.csv.gz", index=False)
    F.to_csv(d / "step18_fp_contract.csv", index=False)
    L.to_csv(d / "step18_latency.csv.gz", index=False)
    B.to_csv(d / "step18_build_memory.csv", index=False)
    O.to_csv(d / "step18_offline_parity.csv", index=False)
    (d / "step18_cpp.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    print(json.dumps({k: v for k, v in report.items() if k != "conditions"}, indent=1, ensure_ascii=False, default=str))
    if not quick:
        from benchmark.generate_reports import step18
        step18()
    return report


def redo_offline() -> dict:
    """Yalnızca 4. deneyi (çevrimdışı uyum) yeniden koşar ve kayıtlı veriyi günceller (diğer ölçümlere dokunmaz).
    İlk tam ölçümde kayıtlı dosya varsayılan ayrıştırıcıyla okunmuştu (adım 18 bulgusu)."""
    from benchmark.report_style import step_dirs
    config = load_config()
    d = step_dirs(STEP_SLUG)["data"]
    O, osumm = offline_parity(config)
    O.to_csv(d / "step18_offline_parity.csv", index=False)
    rep = json.loads((d / "step18_cpp.json").read_text())
    rep["offline_parity"] = osumm
    rep["conditions"]["offline_parity_recomputed"] = {
        "at": time.strftime("%Y-%m-%d %H:%M"),
        "why": "ilk tam ölçümde results_offline_test.csv pandas'ın varsayılan ayrıştırıcısıyla okunmuştu; kosinüs, "
               "RMSE ve göreli mesafede son hane farkları görüldü. float_precision='round_trip' ile yeniden okundu."}
    (d / "step18_cpp.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False, default=str))
    return osumm


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "redo_offline":
        redo_offline()
    else:
        main(quick=arg == "quick")
