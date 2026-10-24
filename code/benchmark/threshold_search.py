"""Adım 20 — Golden-section eşik optimizasyonu: ölçüm (val ile seçim, test yalnızca rapor).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.threshold_search      # ~45 dk
    .venv/bin/python -m benchmark.generate_reports step20                                       # yalnızca görseller
    .venv/bin/python -m benchmark.threshold_search dynamic_check   # ~12 dk: dynamic_threshold yolu ölçümle aynı mı?

Kararlar (kullanıcı, adım 20 başı; ILERLEME.md → K25):
  kayıp     : L(T) = −served_rate(T); her T'de kapı val'de yeniden seçilir (kritik tutarsızlık ≤ hedef, K15)
  indeks    : ana deney her T'de YENİDEN KURAR (kümeleme eşiği = 0,5·T, K14); ek deney indeksi sabit tutar
  ağaç      : ağaç başına ayrı eşik (iki golden-section); tek ortak eşik ızgarada karşılaştırılır
  uygulama  : sonuç config'e ELLE işlenir (dynamic_threshold: false kalır)

Bölümler:
  1. ızgara, yeniden kurarak (benchmark.threshold_grid; her T × iki ağaç) — golden-section'ın sağlaması
  2. golden-section, ağaç başına, C++ (spec aralığı: başlangıç ± search_radius, K9 ile kırpılmış)
  3. aynı arama Python yedeğiyle — değerlendirmeler önbellekten (ek kurulum yok): gerçek veride C++ ↔ Python paritesi
  4. indeks sabit: ızgara + golden-section (yalnızca sorgu eşiği değişir)
  5. ortak eşik (ızgaradan) ve spec kaybının bileşenleri
  6. önce (T = başlangıç) ↔ sonra (seçilen T): val ve test, kapılar val'de seçilmiş
Çıktı: results/step20_esik_optimizasyonu/data/
"""
import json
import logging
import math
import os
import platform
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from app.config import load_config

log = logging.getLogger(__name__)
STEP20 = "step20_esik_optimizasyonu"


class MemoLoss:
    """Aynı T için kaybı yeniden hesaplamaz (Python yedeğiyle tekrarda kullanılır); önbellek dışı çağrıları sayar."""

    def __init__(self, loss, cache: dict):
        self.loss, self.cache, self.misses = loss, cache, 0

    def __call__(self, t):
        if t not in self.cache:
            self.misses += 1
            self.cache[t] = self.loss.evaluate(t)
        return self.cache[t]["loss"]


def grid_values(config) -> list[float]:
    g = config.benchmark.threshold_grid
    n = int(round((g.stop - g.start) / g.step)) + 1
    return [round(g.start + i * g.step, 4) for i in range(n)]


def evaluate_fixed_gates(trees, gates, queries, config, d) -> dict:
    """Verilen ağaçlar ve (val'de seçilmiş) kapılarla bir sorgu kümesinde ölçüm — kapı burada SEÇİLMEZ."""
    from app.core.explanation_metrics import cosine_similarity, top1_match
    from app.core.kdtree_python import make_engine
    from app.core.threshold_optimizer import threshold_squared_for
    out = {}
    tot = {"n": 0, "served": 0, "wrong": 0, "hit": 0}
    for kind, (Xq, shap_q) in queries.items():
        tree, (t_norm, g) = trees[kind], gates[kind]
        thr_sq = threshold_squared_for(config, d, t_norm)
        eng = make_engine(config.engine.selected, tree.centroids, config.kdtree.leaf_size)
        idx, _ = eng.nearest_batch(Xq, thr_sq, config.kdtree.epsilon)
        hit = idx != -1
        margin = np.full(len(Xq), np.inf)
        margin[hit] = tree.centroid_margin[idx[hit]]
        served = hit & (margin <= g)
        t1 = np.zeros(len(Xq), bool)
        t1[served] = top1_match(tree.centroid_shap[idx[served]], shap_q[served])
        cos = cosine_similarity(tree.centroid_shap[idx[served]], shap_q[served]) if served.any() else np.array([np.nan])
        out[kind] = {"t_norm": t_norm, "gate": g, "n_queries": int(len(Xq)), "n_centroids": int(len(tree.centroids)),
                     "hit_rate": float(hit.mean()), "served_rate": float(served.mean()), "n_served": int(served.sum()),
                     "top1_served": float(t1[served].mean()) if served.any() else None,
                     "critical_discrepancy": float(1 - t1[served].mean()) if served.any() else None,
                     "cosine_served": float(np.mean(cos))}
        tot["n"] += len(Xq)
        tot["served"] += int(served.sum())
        tot["wrong"] += int((served & ~t1).sum())
        tot["hit"] += int(hit.sum())
    out["overall"] = {"n_queries": tot["n"], "hit_rate": tot["hit"] / tot["n"], "served_rate": tot["served"] / tot["n"],
                      "n_served": tot["served"], "critical_discrepancy": tot["wrong"] / tot["served"]}
    return out


def local_maxima(served: list[float]) -> list[int]:
    """Izgarada yerel en büyükler (düzlükler tek tepe sayılır): tek-modluluk denetimi."""
    idx, i, n = [], 0, len(served)
    while i < n:
        j = i
        while j + 1 < n and served[j + 1] == served[i]:
            j += 1
        left = served[i - 1] if i > 0 else -np.inf
        right = served[j + 1] if j + 1 < n else -np.inf
        if served[i] > left and served[i] > right:
            idx.append((i + j) // 2)
        i = j + 1
    return idx


def run(config) -> dict:
    from app.core.index_builder import build_tree, tree_points
    from app.core.kdtree_cpp import build_info
    from app.core.router import ACCEPT, REJECT
    from app.core.threshold_optimizer import (ThresholdLoss, golden_section_search, search_bounds, threshold_cap,
                                              threshold_squared_for, val_queries)
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks.shap_engine import ShapEngine
    from benchmark.report_style import git_info

    t_all = time.perf_counter()
    to, target = config.threshold_optimizer, config.cache.margin_gate_target
    start = float(config.benchmark.threshold_search_start)
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    d = scaler.d
    engine = ShapEngine(model, config.shap.backend, nthread=8)
    points = tree_points(config, matrices, model, threshold, X_index)
    qval = val_queries(config, matrices, model, threshold, X_index, engine)
    kinds = (ACCEPT, REJECT)
    lo, hi = search_bounds(config, d, start)
    grid = grid_values(config)
    cap = threshold_cap(config, d)
    assert max(grid) < cap, "ızgara K9 sınırını aşıyor"
    log.info("d=%d, başlangıç %.3f, golden aralığı [%.4f, %.4f], K9 sınırı %.4f, ızgara %d nokta", d, start, lo, hi,
             cap, len(grid))

    def loss_for(kind, tag, fixed=None):
        kw = {"fixed_trees": fixed} if fixed is not None else {"points": points, "model": model,
                                                                 "threshold": threshold, "shap_engine": engine}
        return ThresholdLoss(config, scaler, [kind], {kind: qval[kind]}, target, tag=tag, **kw)

    records, curves, traces, searches = [], [], [], {}

    # 1 — ızgara, yeniden kurarak
    t0 = time.perf_counter()
    for kind in kinds:
        L = loss_for(kind, "grid")
        for t in grid:
            L.evaluate(t)
        records += L.records
        curves += L.curves
    t_grid = time.perf_counter() - t0
    log.info("ızgara (yeniden kurarak) bitti: %.0f sn", t_grid)

    # 2–3 — golden-section (C++) ve aynı aramanın Python yedeğiyle tekrarı
    selected = {}
    for kind in kinds:
        L = loss_for(kind, "golden")
        cache: dict = {}
        memo = MemoLoss(L, cache)
        t0 = time.perf_counter()
        res = golden_section_search(memo, lo, hi, to.tolerance, to.max_iterations, backend="cpp")
        secs = time.perf_counter() - t0
        memo(res["x"])                                    # sonuç noktası (orta nokta) da değerlendirilir
        final = cache[res["x"]]
        n_cpp_evals = memo.misses
        memo_py = MemoLoss(L, cache)
        res_py = golden_section_search(memo_py, lo, hi, to.tolerance, to.max_iterations, backend="python")
        parity = (res_py["x"] == res["x"] and memo_py.misses == 0
                  and [(e["x"], e["f"]) for e in res_py["evaluations"]] == [(e["x"], e["f"]) for e in res["evaluations"]])
        rec_by_eval = {r["eval_index"]: r for r in L.records}
        t2e = {}
        for r in L.records:
            t2e.setdefault(r["t_norm"], r)
        for e in res["evaluations"]:
            r = t2e[e["x"]]
            traces.append({"mode": "rebuild", "tree": kind, "backend": res["backend"], **e,
                           "gate": r["gate"], "served_rate": r["served_rate"], "n_centroids": r["n_centroids"],
                           "critical_discrepancy": r["critical_discrepancy"], "build_seconds": r["build_seconds"]})
        # config'e yazılacak değer: golden sonucu tolerans ölçeğinin bir hane altına yuvarlanır ve O NOKTA ayrıca
        # değerlendirilir (kapı, kapsam ve önce ↔ sonra bu noktadan; config'teki değerle birebir aynı indeks)
        digits = int(math.ceil(-math.log10(to.tolerance))) + 1
        t_cfg = round(res["x"], digits)
        memo(t_cfg)
        fr = cache[t_cfg]["per_tree"][kind]
        fx = final["per_tree"][kind]
        selected[kind] = {"t_norm": t_cfg, "gate": fr["gate"], "served_rate": fr["served_rate"],
                          "critical_discrepancy": fr["critical_discrepancy"], "n_centroids": fr["n_centroids"],
                          "golden_x": res["x"], "golden_x_gate": fx["gate"], "golden_x_served_rate": fx["served_rate"],
                          "config_digits": digits}
        searches[f"rebuild_{kind}"] = {
            "mode": "rebuild", "tree": kind, "lo": lo, "hi": hi, "tol": to.tolerance, "max_iter": to.max_iterations,
            "x": res["x"], "a": res["a"], "b": res["b"], "n_iterations": res["n_iterations"],
            "converged": res["converged"], "n_loss_evaluations": len(res["evaluations"]) + 2,
            "n_index_builds": n_cpp_evals, "backend": res["backend"], "seconds": round(secs, 1),
            "best_evaluated": min(({"t_norm": r["t_norm"], "served_rate": r["served_rate"]} for r in rec_by_eval.values()),
                                  key=lambda v: (-v["served_rate"], v["t_norm"])),
            "final": selected[kind], "python_fallback_parity": bool(parity),
            "python_fallback_extra_builds": memo_py.misses}
        records += L.records
        curves += L.curves
        log.info("[%s] golden-section: T=%.5f (%d iterasyon, %d kurulum, %.0f sn) → g=%s served %.4f | Python paritesi %s",
                 kind, res["x"], res["n_iterations"], n_cpp_evals, secs, fr["gate"], fr["served_rate"], parity)

    # 4 — indeks sabit (başlangıç eşiğiyle kurulmuş indeks): ızgara + golden-section
    t0 = time.perf_counter()
    thr0 = threshold_squared_for(config, d, start)
    fixed = {k: build_tree(config, k, *points[k][:2], engine, model, threshold, scaler, thr0)[0] for k in kinds}
    for kind in kinds:
        L = loss_for(kind, "fixed_grid", fixed)
        for t in grid:
            L.evaluate(t)
        records += L.records
        curves += L.curves
        G = loss_for(kind, "fixed_golden", fixed)
        cache = {}
        memo = MemoLoss(G, cache)
        res = golden_section_search(memo, lo, hi, to.tolerance, to.max_iterations, backend="cpp")
        memo(res["x"])
        fr = cache[res["x"]]["per_tree"][kind]
        t2e = {}
        for r in G.records:
            t2e.setdefault(r["t_norm"], r)
        for e in res["evaluations"]:
            r = t2e[e["x"]]
            traces.append({"mode": "fixed_index", "tree": kind, "backend": res["backend"], **e, "gate": r["gate"],
                           "served_rate": r["served_rate"], "n_centroids": r["n_centroids"],
                           "critical_discrepancy": r["critical_discrepancy"], "build_seconds": 0.0})
        searches[f"fixed_{kind}"] = {"mode": "fixed_index", "tree": kind, "lo": lo, "hi": hi, "x": res["x"],
                                     "n_iterations": res["n_iterations"], "converged": res["converged"],
                                     "n_loss_evaluations": len(res["evaluations"]) + 1, "backend": res["backend"],
                                     "final": {"t_norm": res["x"], "gate": fr["gate"], "served_rate": fr["served_rate"],
                                               "critical_discrepancy": fr["critical_discrepancy"]}}
        records += G.records
        curves += G.curves
    t_fixed = time.perf_counter() - t0

    # 5 — ızgara özetleri: en iyi nokta, tek-modluluk, ortak eşik
    R = pd.DataFrame(records)
    grid_summary = {}
    for mode, tag in (("rebuild", "grid"), ("fixed_index", "fixed_grid")):
        for kind in kinds:
            g = R[(R.tag == tag) & (R.tree == kind)].sort_values("t_norm")
            served = g.served_rate.tolist()
            best = g.loc[g.served_rate.idxmax()]
            in_range = g[(g.t_norm >= lo) & (g.t_norm <= hi)]
            best_in = in_range.loc[in_range.served_rate.idxmax()]
            grid_summary[f"{mode}_{kind}"] = {
                "best_t_norm": float(best.t_norm), "best_served_rate": float(best.served_rate), "best_gate": best.gate,
                "best_in_search_range_t_norm": float(best_in.t_norm),
                "best_in_search_range_served_rate": float(best_in.served_rate),
                "local_maxima_t_norm": [float(g.t_norm.iloc[i]) for i in local_maxima(served)],
                "n_local_maxima": len(local_maxima(served))}
    rb = R[R.tag == "grid"]
    common = rb.groupby("t_norm").agg(n_served=("n_served", "sum"), n_queries=("n_queries", "sum")).reset_index()
    common["served_rate"] = common.n_served / common.n_queries
    cbest = common.loc[common.served_rate.idxmax()]
    sum_per_tree = sum(selected[k]["served_rate"] * len(qval[k][0]) for k in kinds) / sum(len(qval[k][0]) for k in kinds)
    grid_summary["common_threshold"] = {"best_t_norm": float(cbest.t_norm), "served_rate": float(cbest.served_rate),
                                        "per_tree_selection_served_rate": float(sum_per_tree)}

    # 6 — önce ↔ sonra (val ve test); kapılar val'de seçilmiş, test yalnızca ölçülür
    X_test = matrices["test"][1]
    shap_test = engine.explain(X_test)
    rej_t = model.predict_proba(X_test) >= threshold
    qtest = {ACCEPT: (X_index["test"][~rej_t], shap_test[~rej_t]), REJECT: (X_index["test"][rej_t], shap_test[rej_t])}
    before_rec = {k: rb[(rb.tree == k) & np.isclose(rb.t_norm, start)].iloc[0] for k in kinds}
    configs = {"before": {k: (start, float(before_rec[k].gate)) for k in kinds},
               "after": {k: (selected[k]["t_norm"], float(selected[k]["gate"])) for k in kinds}}
    trees_cfg = {"before": fixed}
    trees_cfg["after"] = {k: build_tree(config, k, *points[k][:2], engine, model, threshold, scaler,
                                        threshold_squared_for(config, d, selected[k]["t_norm"]))[0] for k in kinds}
    before_after, ba_rows = {}, []
    for name, gates in configs.items():
        before_after[name] = {}
        for split, q in (("val", qval), ("test", qtest)):
            ev = evaluate_fixed_gates(trees_cfg[name], gates, q, config, d)
            before_after[name][split] = ev
            for k, v in ev.items():
                ba_rows.append({"config": name, "split": split, "tree": k, **v})

    commit, dirty = git_info()
    try:
        from app.core import _kdtree_cpp  # noqa: F401
        cpp = build_info()
    except ImportError:
        cpp = None
    report = {
        "step": 20, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "decisions": {"loss": "−served_rate; kapı her T'de val'de yeniden seçilir (kritik tutarsızlık ≤ hedef)",
                      "index": "ana deney yeniden kurarak; ek deney indeks sabit", "per_tree": True,
                      "apply": "config'e elle; dynamic_threshold: false"},
        "conditions": {
            "model_version": model.version, "d": d, "features": scaler.features, "selected_on": "val",
            "n_val": {k: int(len(qval[k][0])) for k in kinds}, "n_test": {k: int(len(qtest[k][0])) for k in kinds},
            "n_index_points": {k: int(len(points[k][0])) for k in kinds},
            "start_t_norm": start, "search_radius": to.search_radius, "tolerance": to.tolerance,
            "max_iterations": to.max_iterations, "search_range": [lo, hi], "k9_cap": cap,
            "grid": {"start": grid[0], "stop": grid[-1], "step": config.benchmark.threshold_grid.step, "n": len(grid)},
            "clustering_threshold_scale": config.clustering.threshold_scale, "margin_gate_target": target,
            "gate_grid": "0,20–1,00, adım 0,01 (app/core/gate_rule.py)", "engine": config.engine.selected,
            "leaf_size": config.kdtree.leaf_size, "epsilon": config.kdtree.epsilon,
            "spec_loss": {"w1": to.loss_w1, "w2": to.loss_w2, "error_metric": to.error_metric},
            "cpp": cpp, "machine": f"{platform.machine()} · {platform.platform()}", "python": sys.version.split()[0],
            "caffeinated": os.environ.get("FASTXAI_CAFFEINATED") == "1",
            "git_commit": commit, "git_uncommitted_changes": dirty,
            "seconds": {"grid_rebuild": round(t_grid, 1), "fixed_index": round(t_fixed, 1),
                        "total": round(time.perf_counter() - t_all, 1)}},
        "searches": searches, "grid_summary": grid_summary, "selected": selected,
        "config_values": {"kdtree.dual_threshold": True,
                          **{f"kdtree.threshold_normalized_{k}": selected[k]["t_norm"] for k in kinds},
                          **{f"cache.margin_gate_{k}": selected[k]["gate"] for k in kinds}},
        "before_after": before_after,
    }
    return {"report": report, "records": R, "curves": curves, "traces": pd.DataFrame(traces),
            "before_after": pd.DataFrame(ba_rows)}


def save(out: dict, data_dir=None) -> None:
    from benchmark.report_style import step_dirs
    f = data_dir or step_dirs(STEP20)["data"]
    f.mkdir(parents=True, exist_ok=True)
    out["records"].to_csv(f / "step20_threshold_grid.csv", index=False)
    rows = [{"tag": c["tag"], "mode": c["mode"], "eval_index": c["eval_index"], "tree": c["tree"],
             "t_norm": c["t_norm"], **p} for c in out["curves"] for p in c["points"]]
    pd.DataFrame(rows).to_csv(f / "step20_gate_curves.csv.gz", index=False)
    out["traces"].to_csv(f / "step20_golden_trace.csv", index=False)
    out["before_after"].to_csv(f / "step20_before_after.csv", index=False)
    (f / "step20_threshold.json").write_text(json.dumps(out["report"], indent=2, ensure_ascii=False, default=float),
                                             encoding="utf-8")


def dynamic_check(config) -> dict:
    """dynamic_threshold: true yolu (index_builder.build içinden) gerçek veride ölçümle AYNI eşiği, kapıyı ve kapsamı
    buluyor mu? Başlangıç ölçümünkiyle aynı (threshold_search_start); indeks diske YAZILMAZ."""
    from app.core.index_builder import build
    from app.core.router import ACCEPT, REJECT, DualTreeRouter
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from benchmark.report_style import step_dirs
    f = step_dirs(STEP20)["data"]
    meas = json.loads((f / "step20_threshold.json").read_text())["selected"]
    start = float(config.benchmark.threshold_search_start)
    config.kdtree.dynamic_threshold = config.kdtree.dual_threshold = True
    config.kdtree.threshold_normalized_accept = config.kdtree.threshold_normalized_reject = start
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    trees, stats = build(config, matrices, model, threshold, scaler, X_index)
    dyn = stats["dynamic_threshold"]
    router = DualTreeRouter(trees[ACCEPT], trees[REJECT], config, scaler.d)
    dec = np.where(model.predict_proba(matrices["val"][1]) >= threshold, "REJECTED", "ACCEPTED")
    res = router.query_batch(dec, X_index["val"])
    kinds = (ACCEPT, REJECT)
    served = {k: float(res["is_served"][res["tree_kind"] == k].mean()) for k in kinds}
    out = {"dynamic_selection": dyn["selection"], "dynamic_searches": dyn["searches"],
           "measurement": {k: {x: meas[k][x] for x in ("golden_x", "golden_x_gate", "golden_x_served_rate")} for k in kinds},
           "router_val_served_rate": served,
           "same_threshold": {k: dyn["selection"]["threshold_normalized"][k] == meas[k]["golden_x"] for k in kinds},
           "same_gate": {k: dyn["selection"]["margin_gate"][k] == meas[k]["golden_x_gate"] for k in kinds},
           "same_served_rate": {k: abs(served[k] - meas[k]["golden_x_served_rate"]) < 1e-12 for k in kinds},
           "conditions": {"start_t_norm": start, "git": list(__import__("benchmark.report_style", fromlist=["git_info"]).git_info())}}
    (f / "step20_dynamic_check.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float),
                                                 encoding="utf-8")
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("app.core.index_builder").setLevel(logging.WARNING)
    cfg = load_config()
    if "dynamic_check" in sys.argv[1:]:
        r = dynamic_check(cfg)
        log.info("aynı eşik %s, aynı kapı %s, aynı kapsam %s", r["same_threshold"], r["same_gate"], r["same_served_rate"])
        sys.exit(0)
    quick = "quick" in sys.argv[1:]
    if quick:   # kısa deneme: 3 noktalı ızgara, geniş tolerans; rapor verisinin üstüne YAZMAZ (adım 17, D6)
        cfg.benchmark.threshold_grid.start, cfg.benchmark.threshold_grid.stop = 0.10, 0.20
        cfg.benchmark.threshold_grid.step = 0.05
        cfg.threshold_optimizer.tolerance = 0.05
    result = run(cfg)
    save(result, cfg.path("artifacts_dir") / "reports" / "step20_quick" if quick else None)
    log.info("Seçim (val): %s", result["report"]["config_values"])
    log.info("config.yaml'a elle işlenecek; sonra index_builder → gate_selection → offline_eval (K15)")
