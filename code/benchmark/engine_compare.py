"""Adım 19 — Üç yönlü KD-Tree motor karşılaştırması (spec §7.4) ve motor seçimi.

Çalıştırma (Redis/worker gerekmez; ~10–15 dk; makine kullanılmamalı, arka plan uygulamaları kapalı):
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare
    .venv/bin/python -m benchmark.engine_compare quick      # kısa deneme (rapor verisine yazmaz)
    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare step20
        # adım 20 sonrası K24 tekrarı: aynı ölçüm YENİ indeksle; çıktılar results/step20_esik_optimizasyonu/motor_tekrari/
        # (adım 19'un kayıtlı verisine dokunulmaz)

Deneyler (kullanıcı kararları, adım 19):
  E1  Motor × leaf_size: python_pure, scipy (K13 sözleşme sarmalayıcısı), cpp_custom ve referans olarak yalın
      cKDTree (scipy_raw: query k=1; eşitlik kuralını garanti etmez → seçime girmez). leaf_size [1 … 256]
      (saf Python yalnızca birkaç değerde). Tekil sorgu (API yolu; sorgu başına perf_counter_ns) ve toplu sorgu.
      Önce val sorgularıyla (SEÇİM), sonra test sorgularıyla (RAPOR) aynı ölçüm. Turlar, motorlar dönüşümlü sırada.
      Her turdan önce soğuma + boşta CPU kapısı; tur sırasında bizim dışımızdaki CPU > BG_RUN_MAX ya da anlık görüntü
      boşluğu > MAX_GAP ise tur GEÇERSİZ, bir kez tekrarlanır (adım 17 kuralı). Kurulum süresi ve bellek.
  E2  Hit / miss kırılımı: E1'in sorgu başına süreleri, sorgunun sonucu (miss; hit ise eşiğe göre uzaklık) ile.
  E3  Uçtan uca API etkisi: aynı istekler servis içinden (sync mod, bellek deposu, Redis yok) scipy ve C++
      motoruyla; ilk yanıt ve önbellek aşaması (spec §7.3 entegrasyon maliyeti).
  E4  ε-yaklaşık arama: ε ∈ EPS_GRID, C++ ve scipy; hız ↔ doğruluk (centroid / hit / served / gösterilen ana neden
      değişimi, ε = 0'a göre). Sistem ε = 0 kalır (yasal uyumluluk); yalnızca bulgu.

Seçim kuralı (kullanıcı kararı): val'de, iki ağacın sorguları birlikte, tekil sorgu p50'si en düşük motor; p99'u
diğer sözleşme motorlarının p99'undan kötü olmamalı; parite %100 olmalı. Motorun leaf_size'ı da aynı ölçütle
(p50) seçilir. Sonuç config.yaml'a ELLE işlenir (engine.selected, kdtree.leaf_size); betik yalnızca önerir.

Çıktılar (yalnızca VERİ; görseller benchmark.generate_reports step19):
  results/step19_motor_karsilastirma/data/ step19_single.csv.gz, step19_batch.csv, step19_queries.csv.gz,
  step19_build_memory.csv, step19_api.csv.gz, step19_epsilon.csv, step19_engines.json
"""
import gc
import json
import logging
import math
import os
import sys
import time

import numpy as np
import pandas as pd

from app.config import load_config
from benchmark.cpp_check import CpuSampler, _busy_seconds, _own_seconds, idle_gate, load_queries
from benchmark.report_style import git_info

log = logging.getLogger(__name__)
STEP_SLUG = "step19_motor_karsilastirma"
LEAF_GRID = [1, 2, 4, 8, 16, 32, 64, 128, 256]
LEAF_GRID_PURE = [8, 32, 128]
FAST_ENGINES = ["cpp_custom", "scipy", "scipy_raw"]
CONTRACT_ENGINES = ["cpp_custom", "scipy", "python_pure"]
EPS_GRID = [0.0, 0.1, 0.25, 0.5, 1.0]
BG_RUN_MAX, MAX_GAP, MAX_RETRIES = 18.0, 2.0, 1
FULL = {"n_single": 3000, "n_single_pure": 300, "batch_reps": 5, "rounds": 2, "warmup": 200,
        "build_reps": 3, "memory_copies": 5, "api_requests": 2000, "api_rounds": 2, "eps_queries": 5000}
QUICK = {"n_single": 300, "n_single_pure": 50, "batch_reps": 2, "rounds": 1, "warmup": 30,
         "build_reps": 1, "memory_copies": 2, "api_requests": 200, "api_rounds": 1, "eps_queries": 500}
SEED = 42


# ------------------------------------------------------------------ yalın cKDTree (referans)
class ScipyRaw:
    """scipy cKDTree'nin sözleşme sarmalayıcısız hâli: query(k=1). Eşitlikte en küçük indeksi garanti etmez ve
    mesafe kanonik değil (scipy'nin kendi toplaması) → seçime girmez; yalnızca "farkın ne kadarı sarmalayıcıdan"
    sorusunun cevabı."""
    name = "scipy_raw"

    def __init__(self, points, leaf_size):
        from scipy.spatial import cKDTree
        self.n = len(points)
        self._t = cKDTree(np.asarray(points, np.float64), leafsize=leaf_size)

    def nearest(self, q, thr_sq, eps=0.0):
        d, i = self._t.query(np.asarray(q, np.float64), k=1, eps=eps,
                             distance_upper_bound=np.nextafter(math.sqrt(thr_sq), np.inf))
        return (-1, math.inf) if i == self.n else (int(i), float(d) ** 2)

    def nearest_batch(self, Q, thr_sq, eps=0.0):
        d, i = self._t.query(np.asarray(Q, np.float64), k=1, eps=eps,
                             distance_upper_bound=np.nextafter(math.sqrt(thr_sq), np.inf))
        miss = i == self.n
        return np.where(miss, -1, i), np.where(miss, np.inf, d ** 2)


def make(name, points, leaf):
    if name == "scipy_raw":
        return ScipyRaw(points, leaf)
    from app.core.kdtree_python import make_engine
    e = make_engine(name, points, leaf)
    assert e.name == name, f"{name} istendi, {e.name} kuruldu (C++ modülü derli mi?)"
    return e


def configs():
    out = [(e, L) for L in LEAF_GRID for e in FAST_ENGINES]
    out += [("python_pure", L) for L in LEAF_GRID_PURE]
    return out


# ------------------------------------------------------------------ E1 + E2
def query_info(config, trees, meta, Q, picks) -> pd.DataFrame:
    """Her ölçülen sorgunun sonucu (C++ motoru; parite adım 18'de kanıtlı): hit/miss, eşiğe göre uzaklık, centroid."""
    rows = []
    for (split, kind), idx in picks.items():
        X = Q[(split, kind)][idx]
        thr = config.threshold_squared(kind, meta["d"])
        i, s = make("cpp_custom", trees[kind].centroids, 32).nearest_batch(X, thr, 0.0)
        rows.append(pd.DataFrame({"split": split, "tree": kind, "q": np.arange(len(X)), "centroid": i,
                                  "rel_distance": np.where(i == -1, np.nan, np.sqrt(s / thr))}))
    return pd.concat(rows, ignore_index=True)


def run_round(config, trees, meta, Q, picks, split, rnd, prm, order_rev):
    eps, rows_s, rows_b = 0.0, [], []
    built = {}
    for kind in ("accept", "reject"):
        for e, L in configs():
            built[(kind, e, L)] = make(e, trees[kind].centroids, L)
    cfgs = configs()[::-1] if order_rev else configs()
    sampler = CpuSampler()
    sampler.start()
    t0w, sys0, own0 = time.time(), _busy_seconds(), _own_seconds()
    for kind in ("accept", "reject"):
        X = Q[(split, kind)][picks[(split, kind)]]
        thr = config.threshold_squared(kind, meta["d"])
        for e, L in cfgs:
            eng = built[(kind, e, L)]
            n = prm["n_single_pure"] if e == "python_pure" else len(X)
            for q in X[:prm["warmup"]]:
                eng.nearest(q, thr, eps)
            gc.disable()
            for j in range(n):
                q = X[j]
                t = time.perf_counter_ns()
                eng.nearest(q, thr, eps)
                rows_s.append((split, rnd, kind, e, L, j, time.perf_counter_ns() - t))
            gc.enable()
            if e != "python_pure":
                eng.nearest_batch(X[:prm["warmup"]], thr, eps)
                for rep in range(prm["batch_reps"]):
                    t = time.perf_counter_ns()
                    eng.nearest_batch(X, thr, eps)
                    rows_b.append((split, rnd, kind, e, L, rep, time.perf_counter_ns() - t, len(X)))
    wall = time.time() - t0w
    other = 100 * max(_busy_seconds() - sys0 - (_own_seconds() - own0), 0.0) / (wall * os.cpu_count())
    sampler.stop_ev.set()
    sampler.join()
    S = pd.DataFrame(sampler.rows)
    gap = float(S.t.diff().max()) if len(S) > 1 else 0.0
    return rows_s, rows_b, {"seconds": round(wall, 1), "other_cpu_percent": round(other, 1),
                            "max_snapshot_gap_s": round(gap, 2), "valid": bool(other <= BG_RUN_MAX and gap <= MAX_GAP)}


def e1(config, trees, meta, Q, prm):
    rng = np.random.default_rng(SEED)
    picks = {k: rng.choice(len(x), min(prm["n_single"], len(x)), replace=False) for k, x in Q.items()}
    S, B, meta_rounds = [], [], []
    for split in ("val", "test"):
        for rnd in range(prm["rounds"]):
            for attempt in range(MAX_RETRIES + 1):
                gate = idle_gate()
                rs, rb, info = run_round(config, trees, meta, Q, picks, split, rnd, prm, order_rev=rnd % 2 == 1)
                info.update({"split": split, "round": rnd, "attempt": attempt, "idle_gate": gate})
                meta_rounds.append(info)
                log.info("E1 %s tur %d deneme %d: %s", split, rnd, attempt, info)
                if info["valid"]:
                    S += rs
                    B += rb
                    break
            else:
                log.warning("E1 %s tur %d: geçerli deneme yok; son deneme kullanılıyor (koşullara yazıldı)", split, rnd)
                S += rs
                B += rb
                meta_rounds[-1]["used_despite_invalid"] = True
    S = pd.DataFrame(S, columns=["split", "round", "tree", "engine", "leaf_size", "q", "ns"])
    B = pd.DataFrame(B, columns=["split", "round", "tree", "engine", "leaf_size", "rep", "ns", "n_queries"])
    return S, B, meta_rounds, picks


def build_memory(trees, prm) -> pd.DataFrame:
    import subprocess
    rows, tmp = [], os.path.join(os.environ.get("TMPDIR", "/tmp"), "fastxai_step19_centroids.npz")
    np.savez(tmp, accept=trees["accept"].centroids, reject=trees["reject"].centroids)
    for kind in ("accept", "reject"):
        for e, L in configs():
            reps = prm["build_reps"] if e != "python_pure" else 1
            for r in range(reps):
                gc.collect()
                t = time.perf_counter()
                eng = make(e, trees[kind].centroids, L)
                rows.append({"tree": kind, "engine": e, "leaf_size": L, "metric": "build_seconds", "rep": r,
                             "value": time.perf_counter() - t})
                if e == "cpp_custom" and r == 0:
                    rows += [{"tree": kind, "engine": e, "leaf_size": L, "metric": m, "rep": 0,
                              "value": float(getattr(eng, m))} for m in ("memory_bytes", "node_count", "max_depth")]
                del eng
            if kind == "accept":                                # RSS: ayrı süreçte K kopya (onay ağacı)
                k = prm["memory_copies"] if e != "python_pure" else 2
                script = ("import gc,psutil,numpy as np\nfrom benchmark.engine_compare import make\n"
                          f"C=np.load({tmp!r})['accept'];make({e!r},C[:64],{L});gc.collect()\n"
                          "p=psutil.Process();r0=p.memory_info().rss\n"
                          f"keep=[make({e!r},C,{L}) for _ in range({k})];gc.collect()\n"
                          f"print((p.memory_info().rss-r0)/{k})\n")
                out = subprocess.run([sys.executable, "-c", script], check=True, capture_output=True, text=True,
                                     cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                rows.append({"tree": kind, "engine": e, "leaf_size": L, "metric": "rss_bytes_per_tree", "rep": 0,
                             "value": float(out.stdout.strip().splitlines()[-1])})
    return pd.DataFrame(rows)


def summarize_single(S: pd.DataFrame, split: str) -> dict:
    """Motor × leaf_size: iki ağaç birlikte ve ağaç başına p50 / p95 / p99 (µs). "Birlikte" = iki ağaçtan EŞİT sayıda
    ölçülen sorgu (n_single'ar) birleştirilir; trafik ağırlıklı DEĞİL (val'de onay payı ~%67). Adım 19 kontrolünde
    trafik ağırlıklı yüzdeliklerle de denendi: seçim aynı (C++, leaf_size 32)."""
    out = {}
    g0 = S[S.split == split]
    for (e, L), g in g0.groupby(["engine", "leaf_size"]):
        us = g.ns.to_numpy() / 1e3
        d = {"pooled": dict(zip(("p50", "p95", "p99"), np.round(np.percentile(us, [50, 95, 99]), 3).tolist()))}
        for kind, h in g.groupby("tree"):
            d[kind] = dict(zip(("p50", "p95", "p99"), np.round(np.percentile(h.ns / 1e3, [50, 95, 99]), 3).tolist()))
        out[f"{e}/{L}"] = d
    return out


def select(summary_val: dict) -> dict:
    """Kullanıcı kuralı: motor başına en iyi leaf_size (val, birleşik p50); sonra en düşük p50'li sözleşme motoru,
    p99'u diğer sözleşme motorlarının (kendi en iyi leaf_size'larında) p99'undan kötü değilse."""
    best = {}
    for e in CONTRACT_ENGINES:
        cand = {k: v for k, v in summary_val.items() if k.split("/")[0] == e}
        k = min(cand, key=lambda x: (cand[x]["pooled"]["p50"], cand[x]["pooled"]["p99"]))   # eşit p50 → küçük p99
        best[e] = {"leaf_size": int(k.split("/")[1]), **cand[k]["pooled"]}
    order = sorted(best, key=lambda e: (best[e]["p50"], best[e]["p99"]))
    winner, checks = None, []
    for e in order:
        others = [o for o in CONTRACT_ENGINES if o != e]
        ok = all(best[e]["p99"] <= best[o]["p99"] for o in others)
        checks.append({"engine": e, "p50": best[e]["p50"], "p99": best[e]["p99"], "p99_not_worse": ok})
        if ok and winner is None:
            winner = e
    return {"best_leaf_per_engine": best, "checks": checks, "winner": winner,
            "leaf_size": best[winner]["leaf_size"] if winner else None,
            "rule": "val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme "
                    "motorlarından kötü değil; parite %100 (adım 18)"}


# ------------------------------------------------------------------ E3 API
def e3_api(config, prm, leaf: int) -> tuple[pd.DataFrame, list]:
    from app.api.service import build_service
    from benchmark.async_check import payloads_from_test
    payloads = payloads_from_test(config, prm["api_requests"])
    svcs = {}
    for e in ("scipy", "cpp_custom"):
        cfg = load_config()
        cfg.engine.selected = e
        cfg.kdtree.leaf_size = leaf
        cfg.redis.dedup_enabled = False
        svcs[e] = build_service(cfg, explain_mode="sync", result_store="memory")
        assert svcs[e].router.trees["accept"].name == e
    for e, s in svcs.items():                                          # ısınma
        for _, f in payloads[:100]:
            s.predict_and_explain(f)
    rows, rounds = [], []
    for rnd in range(prm["api_rounds"]):
        gate = idle_gate()
        t0w, sys0, own0 = time.time(), _busy_seconds(), _own_seconds()
        order = ("scipy", "cpp_custom") if rnd % 2 == 0 else ("cpp_custom", "scipy")
        for i, (sid, f) in enumerate(payloads):                         # istek istek dönüşümlü: aynı koşul
            for e in order:
                t = time.perf_counter_ns()
                body = svcs[e].predict_and_explain(f)
                ns = time.perf_counter_ns() - t
                tm = body["timings_ms"]
                rows.append({"round": rnd, "engine": e, "i": i, "sk_id": sid, "stage": body["explanation"]["stage"],
                             "wall_ms": ns / 1e6, "cache_ms": tm.get("cache"), "total_ms": tm.get("total"),
                             "centroid_id": body["explanation"].get("centroid_id")})
        wall = time.time() - t0w
        other = 100 * max(_busy_seconds() - sys0 - (_own_seconds() - own0), 0.0) / (wall * os.cpu_count())
        rounds.append({"round": rnd, "idle_gate": gate, "seconds": round(wall, 1), "other_cpu_percent": round(other, 1)})
        log.info("E3 tur %d: %s", rnd, rounds[-1])
    return pd.DataFrame(rows), rounds


# ------------------------------------------------------------------ E4 ε
def e4_eps(config, trees, meta, Q, prm, leaf: int) -> pd.DataFrame:
    from app.core.router import ACCEPT
    rng = np.random.default_rng(SEED + 1)
    rows = []
    for kind in ("accept", "reject"):
        X = Q[("test", kind)]
        X = X[rng.choice(len(X), min(prm["eps_queries"], len(X)), replace=False)]
        thr = config.threshold_squared(kind, meta["d"])
        t = trees[kind]
        gate_g = getattr(config.cache, f"margin_gate_{kind}")
        top1 = np.abs(t.centroid_shap).argmax(axis=1)
        for e in ("cpp_custom", "scipy"):
            eng = make(e, t.centroids, leaf)
            i0, s0 = eng.nearest_batch(X, thr, 0.0)
            for eps in EPS_GRID:
                i, s = eng.nearest_batch(X, thr, eps)
                ns = []
                for q in X[:1000]:
                    tt = time.perf_counter_ns()
                    eng.nearest(q, thr, eps)
                    ns.append(time.perf_counter_ns() - tt)
                served0 = (i0 != -1) & (t.centroid_margin[np.maximum(i0, 0)] <= gate_g)
                served = (i != -1) & (t.centroid_margin[np.maximum(i, 0)] <= gate_g)
                both = served0 & served
                rows.append({"tree": kind, "engine": e, "eps": eps, "n": len(X),
                             "single_p50_us": float(np.median(ns)) / 1e3, "single_p99_us": float(np.percentile(ns, 99)) / 1e3,
                             "centroid_changed": int((i != i0).sum()),
                             "hit_flip": int(((i == -1) != (i0 == -1)).sum()),
                             "served_flip": int((served != served0).sum()),
                             "shown_top1_changed": int((top1[np.maximum(i, 0)] != top1[np.maximum(i0, 0)])[both].sum()),
                             "dist_ratio_max": float(np.nanmax(np.where((i != -1) & (i0 != -1), s / np.where(s0 > 0, s0, np.nan), np.nan)))
                             if ((i != -1) & (i0 != -1) & (s0 > 0)).any() else 1.0})
            log.info("E4 %s/%s bitti", kind, e)
    assert ACCEPT == "accept"
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ ana akış
RECHECK_DIRS = {"step20": ("step20_esik_optimizasyonu", "motor_tekrari"),   # adım 20 sonrası tekrar (K24)
                "step22": ("step22_karsilastirmalar", "motor_tekrari")}     # adım 22: ideal indeksle tekrar (K24)
RECHECK_DIR = RECHECK_DIRS["step20"]


def main(quick: bool = False, recheck: bool | str = False) -> dict:
    import platform
    import scipy
    from app.core.kdtree_cpp import build_info
    from benchmark.report_style import step_dirs
    prm = QUICK if quick else FULL
    config = load_config()
    version, trees, meta, Q = load_queries(config)
    log.info("E1 motor × leaf_size")
    S, B, rounds, picks = e1(config, trees, meta, Q, prm)
    info = query_info(config, trees, meta, Q, picks)
    log.info("kurulum + bellek")
    BM = build_memory(trees, prm)
    sel = select(summarize_single(S, "val"))
    log.info("seçim (val): %s", sel)
    log.info("E3 API")
    A, api_rounds = e3_api(config, prm, sel["leaf_size"] or config.kdtree.leaf_size)
    log.info("E4 ε")
    E = e4_eps(config, trees, meta, Q, prm, sel["leaf_size"] or config.kdtree.leaf_size)
    commit, dirty = git_info()
    report = {
        "conditions": {
            "machine": f"{platform.machine()} / {platform.system()} (Apple M1, 8 GB)", "date": time.strftime("%Y-%m-%d %H:%M"),
            "quick": quick, "recheck_after_step20": recheck == "step20" or recheck is True, "recheck": recheck or None, "params": prm, "model_version": version, "d": meta["d"],
            "n_centroids": {k: int(len(trees[k].centroids)) for k in ("accept", "reject")},
            "threshold_squared": {k: config.threshold_squared(k, meta["d"]) for k in ("accept", "reject")},
            "epsilon_system": config.kdtree.epsilon, "leaf_grid": LEAF_GRID, "leaf_grid_pure": LEAF_GRID_PURE,
            "eps_grid": EPS_GRID, "n_queries": {f"{s_}/{k}": int(len(x)) for (s_, k), x in Q.items()},
            "pooling": "iki ağaçtan eşit sayıda sorgu (trafik ağırlıklı değil)", "config_before": {"engine": config.engine.selected, "leaf_size": config.kdtree.leaf_size},
            "cpp": build_info(), "scipy_version": scipy.__version__, "python": platform.python_version(),
            "timing": "perf_counter_ns, tek iş parçacığı, gc kapalı (tekil); motorlar dönüşümlü turlar; geçerlilik: "
                      f"dış CPU ≤ %{BG_RUN_MAX}, anlık görüntü boşluğu ≤ {MAX_GAP} sn, en fazla {MAX_RETRIES} tekrar",
            "sleep_prevention": "caffeinate -dimu" if os.environ.get("FASTXAI_CAFFEINATED") else None,
            "rounds": rounds, "api_rounds": api_rounds, "git_commit": commit, "git_uncommitted_changes": dirty},
        "single_val": summarize_single(S, "val"), "single_test": summarize_single(S, "test"),
        "selection": sel,
    }
    dirs = None
    if quick:
        d = config.path("artifacts_dir") / "reports" / "step19_quick"
        d.mkdir(parents=True, exist_ok=True)
    elif recheck:
        from benchmark.report_style import RESULTS_DIR
        base = RESULTS_DIR.joinpath(*RECHECK_DIRS["step20" if recheck is True else recheck])
        dirs = {"base": base, "figures": base / "figures", "tables": base / "tables", "data": base / "data"}
        for p_ in dirs.values():
            p_.mkdir(parents=True, exist_ok=True)
        d = dirs["data"]
    else:
        d = step_dirs(STEP_SLUG)["data"]
    S.to_csv(d / "step19_single.csv.gz", index=False)
    B.to_csv(d / "step19_batch.csv", index=False)
    info.to_csv(d / "step19_queries.csv.gz", index=False)
    BM.to_csv(d / "step19_build_memory.csv", index=False)
    A.to_csv(d / "step19_api.csv.gz", index=False)
    E.to_csv(d / "step19_epsilon.csv", index=False)
    (d / "step19_engines.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(sel, indent=1, ensure_ascii=False))
    if not quick:
        from benchmark.generate_reports import step19
        step19(dirs)
    return report


def resummarize() -> dict:
    """Ölçüm YAPMADAN, kayıtlı tekil sorgu verisinden özet ve seçimi yeniden hesaplar (seçim kuralı düzeltilince)."""
    from benchmark.report_style import step_dirs
    d = step_dirs(STEP_SLUG)["data"]
    rep = json.loads((d / "step19_engines.json").read_text())
    S = pd.read_csv(d / "step19_single.csv.gz")
    rep["single_val"], rep["single_test"] = summarize_single(S, "val"), summarize_single(S, "test")
    rep["selection"] = select(rep["single_val"])
    rep["conditions"]["summary_recomputed_at"] = time.strftime("%Y-%m-%d %H:%M")
    (d / "step19_engines.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False, default=str))
    return rep["selection"]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "resummarize":
        print(resummarize())
    else:
        main(quick=arg == "quick", recheck=arg if arg in RECHECK_DIRS else False)
