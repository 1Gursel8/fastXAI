"""Adım 22 — Bileşen taramalarının ek deneyleri (çevrimdışı; seçim val'de, test yalnızca nihai rapor).

    .venv/bin/python -m benchmark.ablation_extra spaces          # uzay karşılaştırma yöntemleri A, B, D (val)
    .venv/bin/python -m benchmark.ablation_extra batch           # toplu TreeSHAP kazancı (batch_speedup)
    .venv/bin/python -m benchmark.ablation_extra saturation      # doygunluk eğrisi (ideal yapılandırma)
    .venv/bin/python -m benchmark.ablation_extra epsilon         # ε-yaklaşık arama (ideal yapılandırma)
    .venv/bin/python -m benchmark.ablation_extra verification    # doğrulama oranı × strateji (ideal yapılandırma)
    .venv/bin/python -m benchmark.ablation_extra seeds           # model tohumu oynaklığı (K27 #8)

`saturation`, `epsilon`, `verification`, `seeds` ideal yapılandırmayı artifacts/step22/ideal.json'dan okur
(benchmark.ideal_selection yazar). Çıktılar results/step22_karsilastirmalar/<konu>/data/.
"""
import copy
import gc
import hashlib
import json
import logging
import os
import sys
import time

import numpy as np
import pandas as pd

from app.config import load_config
from benchmark.ablation import (STEP22, Ctx, arm_specs, conditions, evaluate, make_space, rebuild_arm,
                                resolve_features, run_arm, single_latency, work_dir)

log = logging.getLogger(__name__)


def out_dirs(topic):
    from benchmark.report_style import step_dirs
    return step_dirs(f"{STEP22}/{topic}")


def load_ideal(config) -> dict:
    f = work_dir(config) / "ideal.json"
    if not f.exists():
        raise SystemExit("ideal.json yok: önce benchmark.ideal_selection select")
    return json.loads(f.read_text())


# ======================================================================== A / B / D uzay yöntemleri (K12)
SPACE_ARMS = ["d3", "d4", "d5", "d6", "d7", "d8", "base", "d11", "d15", "d20", "dratio", "feat_amt_credit", "feat_credit_goods"]


def space_methods(ctx) -> list:
    """Her öznitelik uzayı için (val): A rastgele çiftler (hepsi / sınıra yakın / uzak), B kendi karar ağacındaki
    en yakın X_fit kaydı (ham kayıt: centroid'li sistemin üst sınırı), D mesafeye göre katmanlı çiftler.

    Mesafe birimi her uzayda spec §2.1'in boyuttan bağımsız birimi: u = 0,15 · √d (t_norm = 0,15'in gerçek eşiği;
    adım 9 ile aynı). Böylece bin sınırları uzaylar arasında aynı anlamı taşır."""
    from scipy.spatial import cKDTree
    from scipy.stats import spearmanr
    from app.core.explanation_metrics import cosine_similarity, top1_match
    from benchmark.hypothesis_test import pair_distances, random_pairs, same_partition, stratified_pairs
    h = ctx.config.hypothesis
    specs = {s["name"]: s for s in arm_specs()}
    shap_v = ctx.shap("val")
    rej_v, near_v = ctx.rej["val"], ctx.near["val"]
    rows, bins = [], []
    for name in SPACE_ARMS:
        spec = specs[name]
        t0 = time.perf_counter()
        feats = resolve_features(ctx, spec)
        XI, scaler = make_space(ctx, feats, splits=("fit", "val"))
        d = scaler.d
        unit = 0.15 * np.sqrt(d)
        rng = np.random.default_rng(h.random_seed)
        XV = XI["val"]
        res = {"space": name, "label": spec["label"], "d": d, "unit": unit}
        # A
        for g, idx in (("all", np.arange(len(XV))), ("near", np.flatnonzero(near_v)), ("far", np.flatnonzero(~near_v))):
            i, j = random_pairs(rng, idx, h.pairs_per_group)
            dist = pair_distances(XV, i, j)
            cos = cosine_similarity(shap_v[i], shap_v[j])
            res[f"A_{g}_rho_cos"] = float(spearmanr(dist, cos)[0])
            res[f"A_{g}_share_same_partition"] = float(same_partition(XV, i, j, scaler.sentinel).mean())
            res[f"A_{g}_share_within_unit"] = float((dist <= unit).mean())
        # B: kendi karar ağacındaki en yakın fit kaydı
        q = rng.choice(len(XV), h.nn_queries, replace=False)
        nn_idx, nn_d = np.empty(len(q), np.int64), np.empty(len(q))
        for kind in ("accept", "reject"):
            fm = ctx.rej["fit"] if kind == "reject" else ~ctx.rej["fit"]
            fr = np.flatnonzero(fm)
            qm = rej_v[q] == (kind == "reject")
            dd, loc = cKDTree(XI["fit"][fr]).query(XV[q[qm]], k=1)
            nn_idx[qm], nn_d[qm] = fr[loc], dd
        shap_nn = ctx.engine.explain(ctx.X["fit"].iloc[nn_idx])
        t1 = top1_match(shap_nn, shap_v[q])
        cosb = cosine_similarity(shap_nn, shap_v[q])
        rel = nn_d / unit
        res["B_rho_dist_cos"] = float(spearmanr(nn_d, cosb)[0])
        res["B_share_within_unit"] = float((rel <= 1).mean())
        res["B_top1_within_unit"] = float(t1[rel <= 1].mean()) if (rel <= 1).any() else None
        res["B_top1_all"] = float(t1.mean())
        res["B_cos_within_unit"] = float(cosb[rel <= 1].mean()) if (rel <= 1).any() else None
        edges = [0.0] + list(h.distance_bins_rel) + [np.inf]
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (rel > lo) & (rel <= hi) if lo > 0 else (rel <= hi)
            if m.any():
                bins.append({"space": name, "method": "B", "lo": lo, "hi": hi, "n": int(m.sum()),
                             "share": float(m.mean()), "top1": float(t1[m].mean()), "cosine": float(cosb[m].mean())})
        # D: katmanlı çiftler (val ↔ val)
        rng_d = np.random.default_rng(h.stratified_seed)
        strata, seen = stratified_pairs(rng_d, XV, unit, h.stratified_bins_rel, h.stratified_pool_pairs,
                                        h.stratified_per_bin)
        ai, aj, ad = [], [], []
        for lo, hi, i, j, dist in strata:
            if not len(i):
                bins.append({"space": name, "method": "D", "lo": lo, "hi": hi, "n": 0})
                continue
            sd = rej_v[i] == rej_v[j]
            t1d = top1_match(shap_v[i], shap_v[j])
            cd = cosine_similarity(shap_v[i], shap_v[j])
            bins.append({"space": name, "method": "D", "lo": lo, "hi": hi, "n": int(len(i)), "top1": float(t1d.mean()),
                         "cosine": float(cd.mean()), "share_same_decision": float(sd.mean()),
                         "top1_same_decision": float(t1d[sd].mean()) if sd.any() else None})
            ai.append(i); aj.append(j); ad.append(dist)
        ai, aj, ad = np.concatenate(ai), np.concatenate(aj), np.concatenate(ad)
        res["D_rho_dist_cos"] = float(spearmanr(ad, cosine_similarity(shap_v[ai], shap_v[aj]))[0])
        res["D_rho_dist_top1"] = float(spearmanr(ad, top1_match(shap_v[ai], shap_v[aj]))[0])
        inner = ad <= unit
        res["D_top1_within_unit"] = float(top1_match(shap_v[ai][inner], shap_v[aj][inner]).mean()) if inner.any() else None
        res["D_pool_pairs_drawn"] = int(seen)
        res["seconds"] = round(time.perf_counter() - t0, 1)
        rows.append(res)
        log.info("[uzay %s] d=%d A ρ=%.3f | B eşik içi %.3f top-1 %.3f | D ρ(cos)=%.3f top-1(≤u)=%s (%.0f s)", name, d,
                 res["A_all_rho_cos"], res["B_share_within_unit"], res["B_top1_within_unit"] or float("nan"),
                 res["D_rho_dist_cos"], res["D_top1_within_unit"], res["seconds"])
        gc.collect()
    dirs = out_dirs("uzay_yontemleri")
    pd.DataFrame(rows).to_csv(dirs["data"] / "step22_space_methods.csv", index=False)
    pd.DataFrame(bins).to_csv(dirs["data"] / "step22_space_bins.csv", index=False)
    (dirs["data"] / "step22_space_methods.json").write_text(json.dumps({"conditions": conditions(ctx.config, {
        "split": "val", "unit": "0,15·√d", "pairs_per_group": h.pairs_per_group, "nn_queries": h.nn_queries,
        "stratified_per_bin": h.stratified_per_bin, "stratified_pool_pairs": h.stratified_pool_pairs,
        "model_version": ctx.model.version})}, indent=1, default=float))
    return rows


# ======================================================================== toplu TreeSHAP kazancı
def batch_speedup(ctx, sizes=(1, 10, 50, 100, 250, 500, 1000, 2000, 5000), reps=5) -> pd.DataFrame:
    """Örnek başına TreeSHAP süresi ↔ toplu boyut (nthread = 1, worker düzeni; spec §4.1 batch_speedup)."""
    from app.tasks.shap_engine import ShapEngine
    eng = ShapEngine(ctx.model, ctx.config.shap.backend, nthread=1)
    X = ctx.X["test"]
    rng = np.random.default_rng(42)
    rows = []
    eng.explain(X.iloc[:200])
    for rep in range(reps):
        for n in sizes:
            k = max(1, min(5000 // n, 200)) if n < 100 else 1     # küçük boyutlarda aynı toplam iş için tekrar
            idx = rng.choice(len(X), n * k, replace=False)
            Xs = X.iloc[idx].to_numpy(np.float32)
            t0 = time.perf_counter()
            for b in range(k):
                eng.explain(Xs[b * n:(b + 1) * n])
            el = time.perf_counter() - t0
            rows.append({"rep": rep, "batch_size": n, "calls": k, "seconds": el, "us_per_sample": el / (n * k) * 1e6})
    df = pd.DataFrame(rows)
    dirs = out_dirs("toplu_islem")
    df.to_csv(dirs["data"] / "step22_batch.csv", index=False)
    (dirs["data"] / "step22_batch.json").write_text(json.dumps({"conditions": conditions(ctx.config, {
        "nthread": 1, "backend": ctx.config.shap.backend, "reps": reps, "split": "test (yalnızca süre; doğruluk yok)",
        "model_version": ctx.model.version})}, indent=1))
    log.info("toplu: %s", df.groupby("batch_size")["us_per_sample"].median().round(1).to_dict())
    return df


# ======================================================================== ideal kolun yeniden kurulumu
def ideal_trees(ctx, ideal):
    spec = ideal["spec"]
    cfg, trees, scaler, XI, stats = rebuild_arm(ctx, spec, ideal["t_norm"], ideal["gates"])
    return spec, cfg, trees, scaler, XI, stats


# ======================================================================== doygunluk eğrisi (spec §7.1)
def saturation(ctx, ideal, sizes=(1000, 5000, 25000, 50000, 100000), seeds=(0, 1, 2)) -> pd.DataFrame:
    """İndeks büyüklüğü ↔ hit / kapsam / top-1 (val). Kurulum noktalarından rastgele alt örnek (iki ağaçta aynı oran;
    sıra korunur); tam küme ve havuzla genişletilmiş küme (fit + centroid_pool) ek noktalar. Eşik ideal yapılandırmanın
    eşiği; kapı her boyutta val'de yeniden seçilir (kural: wilson_upper) ve ayrıca ideal kapı sabit tutularak ölçülür."""
    from app.core.gate_rule import gate_curve, select_gate
    from app.core.index_builder import build_tree
    from app.core.threshold_optimizer import threshold_squared_for
    from benchmark.ablation import arm_config, arm_points
    spec = ideal["spec"]
    cfg = arm_config(ctx, spec)
    feats = resolve_features(ctx, spec)
    XI, scaler = make_space(ctx, feats)
    rows = []
    full = arm_points(ctx, XI, spec["pool"])
    both = arm_points(ctx, XI, "both")
    n_full = sum(len(full[k][0]) for k in full)
    plan = [(n, s) for n in sizes for s in seeds if n < n_full] + [(n_full, 0)]
    if spec["pool"] != "both":
        plan.append((sum(len(both[k][0]) for k in both), 0))
    for n_target, seed in plan:
        src = both if n_target > n_full else full
        rng = np.random.default_rng(seed)
        frac = min(1.0, n_target / sum(len(src[k][0]) for k in src))
        trees, n_pts = {}, 0
        for kind in ("accept", "reject"):
            xi, xm, npool = src[kind]
            m = np.sort(rng.choice(len(xi), max(1, int(round(frac * len(xi)))), replace=False)) if frac < 1 else np.arange(len(xi))
            thr_sq = threshold_squared_for(cfg, scaler.d, ideal["t_norm"][kind])
            trees[kind], _ = build_tree(cfg, kind, np.ascontiguousarray(xi[m]), xm[m], ctx.engine, ctx.model,
                                        ctx.threshold, scaler, thr_sq)
            n_pts += len(m)
        summ, df = evaluate(ctx, cfg, trees, ideal["t_norm"], ideal["gates"], XI["val"], "val", spec["boundary"],
                            scaler.d, with_kendall=False)
        # kapı bu boyutta yeniden (val)
        resel = {}
        for kind in ("accept", "reject"):
            sub = df[df["tree"] == kind]
            pts = gate_curve(sub["eligible"].to_numpy(), sub["margin"].to_numpy(), sub["top1"].to_numpy(bool))
            b = select_gate(pts, spec["target"], spec["rule"], 0.95)
            resel[kind] = (b["gate"] if b else None, b["n_served"] if b else 0, len(sub))
        rows.append({"n_points": n_pts, "seed": seed, "pool_expanded": n_target > n_full,
                     "n_centroids": sum(len(t.centroids) for t in trees.values()),
                     "hit_rate": summ["overall"]["hit_rate"], "served_rate_fixed_gate": summ["overall"]["served_rate"],
                     "critical_discrepancy_fixed_gate": summ["overall"]["critical_discrepancy"],
                     "top1_hit": summ["overall"]["top1_hit"],
                     "served_rate_reselected": sum(v[1] for v in resel.values()) / sum(v[2] for v in resel.values()),
                     "gate_accept": resel["accept"][0], "gate_reject": resel["reject"][0],
                     "hit_rate_accept": summ["accept"]["hit_rate"], "hit_rate_reject": summ["reject"]["hit_rate"]})
        log.info("[doygunluk] n=%d tohum %d → hit %.4f, kapsam (kapı yeniden) %.4f", n_pts, seed,
                 rows[-1]["hit_rate"], rows[-1]["served_rate_reselected"])
        gc.collect()
    df = pd.DataFrame(rows)
    dirs = out_dirs("doygunluk")
    df.to_csv(dirs["data"] / "step22_saturation.csv", index=False)
    (dirs["data"] / "step22_saturation.json").write_text(json.dumps({"conditions": conditions(ctx.config, {
        "split": "val", "ideal": ideal["spec"]["name"], "t_norm": ideal["t_norm"], "gates": ideal["gates"],
        "seeds": list(seeds), "model_version": ctx.model.version})}, indent=1, default=float))
    return df


# ======================================================================== ε-yaklaşık arama
def epsilon_sweep(ctx, ideal, eps_grid=(0.0, 0.1, 0.25, 0.5, 1.0)) -> pd.DataFrame:
    from app.core.explanation_metrics import top1_match
    from app.core.kdtree_python import make_engine
    from app.core.threshold_optimizer import threshold_squared_for
    spec, cfg, trees, scaler, XI, _ = ideal_trees(ctx, ideal)
    rej = ctx.rej["val"]
    rows, base = [], {}
    for eps in eps_grid:
        c2 = copy.deepcopy(cfg)
        c2.kdtree.epsilon = eps
        summ, df = evaluate(ctx, c2, trees, ideal["t_norm"], ideal["gates"], XI["val"], "val", spec["boundary"],
                            scaler.d, with_kendall=False)
        lat = single_latency(c2, trees, ideal["t_norm"], XI["val"], rej, scaler.d)
        bt = {}
        for kind in ("accept", "reject"):
            eng = make_engine(c2.engine.selected, trees[kind].centroids, c2.kdtree.leaf_size)
            Q = XI["val"][rej == (kind == "reject")]
            thr = threshold_squared_for(c2, scaler.d, ideal["t_norm"][kind])
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                eng.nearest_batch(Q, thr, eps)
                ts.append(time.perf_counter() - t0)
            bt[kind] = float(np.median(ts)) / len(Q) * 1e6
        if eps == 0.0:
            base = df
        rows.append({"epsilon": eps, "served_rate": summ["overall"]["served_rate"],
                     "critical_discrepancy": summ["overall"]["critical_discrepancy"],
                     "hit_rate": summ["overall"]["hit_rate"],
                     "centroid_changed": float((df["centroid_id"] != base["centroid_id"]).mean()),
                     "hit_changed": float((df["hit"] != base["hit"]).mean()),
                     "served_changed": float((df["served"] != base["served"]).mean()),
                     "single_p50_us": lat["overall"]["p50_us"], "single_p99_us": lat["overall"]["p99_us"],
                     "batch_us_accept": bt["accept"], "batch_us_reject": bt["reject"]})
        log.info("[ε %.2f] %s", eps, rows[-1])
    df = pd.DataFrame(rows)
    dirs = out_dirs("epsilon")
    df.to_csv(dirs["data"] / "step22_epsilon.csv", index=False)
    (dirs["data"] / "step22_epsilon.json").write_text(json.dumps({"conditions": conditions(ctx.config, {
        "split": "val", "ideal": spec["name"], "note": "sistem ε = 0 kalır (K24); yalnızca bulgu",
        "model_version": ctx.model.version})}, indent=1))
    return df


# ======================================================================== doğrulama oranı × strateji (K17)
def verification_sweep(ctx, ideal, B=300) -> pd.DataFrame:
    """Sunulan val başvuruları üzerinde benzetim (TreeSHAP gerçekten hesaplanır → CPU ölçümü gerçek):
      bütçe = oran × sunulan; random (u = sha256(tohum + x_model) < oran, K20 örneklemesi), priority (puanı en yüksek
      bütçe kadarı), hybrid (bütçenin yarısı rastgele, kalanı öncelikli). Puanlar: margin_to_gate, boundary, combined.
    Ölçüler: doğrulanan sayı, toplu TreeSHAP CPU süresi, yakalanan / düzeltilmeden kalan kritik tutarsızlık,
    rastgele kısımdan tutarsızlık oranı tahmini ve gerçek orana göre hatası (+ %95 Wilson GA kapsıyor mu)."""
    from app.core.gate_rule import wilson_interval
    from app.models.decision import boundary_distance
    from app.tasks.shap_engine import ShapEngine
    spec, cfg, trees, scaler, XI, _ = ideal_trees(ctx, ideal)
    summ, df = evaluate(ctx, cfg, trees, ideal["t_norm"], ideal["gates"], XI["val"], "val", spec["boundary"], scaler.d,
                        with_kendall=False)
    S = df[df["served"]].copy()
    S["wrong"] = ~S["top1"].astype(bool)
    rows_idx = S["row"].to_numpy()
    X = ctx.XM("val")[rows_idx]
    seed = str(ctx.config.verification.verification_seed).encode()
    u = np.array([int.from_bytes(hashlib.sha256(seed + x.tobytes()).digest()[:8], "big") / 2**64 for x in X])
    gate = np.where(S["tree"] == "accept", ideal["gates"]["accept"], ideal["gates"]["reject"])
    scores = {"margin_to_gate": S["margin"].to_numpy() / gate,
              "boundary": -boundary_distance(ctx.p["val"][rows_idx], ctx.threshold)}
    r1 = pd.Series(scores["margin_to_gate"]).rank().to_numpy()
    r2 = pd.Series(scores["boundary"]).rank().to_numpy()
    scores["combined"] = (r1 + r2) / 2 + (S["tree"] == "reject").to_numpy() * 1e-3       # eşitlikte red önce
    eng = ShapEngine(ctx.model, ctx.config.shap.backend, nthread=1)
    wrong = S["wrong"].to_numpy()
    n_s, true_rate = len(S), float(wrong.mean())

    def cpu_for(mask):
        if not mask.any():
            return 0.0
        Xs = X[mask]
        t0 = time.process_time()
        for b in range(0, len(Xs), 500):                       # verify_batch_size
            eng.explain(Xs[b:b + 500])
        return time.process_time() - t0

    cpu_full = cpu_for(np.ones(n_s, bool))
    rows = []
    for rate in ctx.config.benchmark.verification_rate_grid:
        budget = int(round(rate * n_s))
        for strat in ctx.config.benchmark.verification_strategy_arms:
            for sc in (["-"] if strat == "random" else list(scores)):
                if strat == "random":
                    ver, rnd = u < rate, u < rate
                elif strat == "priority":
                    ver = np.zeros(n_s, bool)
                    ver[np.argsort(-scores[sc], kind="stable")[:budget]] = True
                    rnd = np.zeros(n_s, bool)
                else:
                    share = ctx.config.benchmark.hybrid_random_share
                    rnd = u < rate * share
                    ver = rnd.copy()
                    rest = budget - int(rnd.sum())
                    order = [i for i in np.argsort(-scores[sc], kind="stable") if not ver[i]][:max(0, rest)]
                    ver[order] = True
                n_rnd = int(rnd.sum())
                est = float(wrong[rnd].mean()) if n_rnd else None
                ci = wilson_interval(int(wrong[rnd].sum()), n_rnd) if n_rnd else (None, None)
                cpu = cpu_full * ver.mean() if strat != "random" else cpu_for(ver)
                rows.append({"rate": rate, "strategy": strat, "score": sc, "n_served": n_s, "n_verified": int(ver.sum()),
                             "cpu_seconds": cpu, "cpu_ratio_to_full": cpu / cpu_full if cpu_full else None,
                             "caught_critical": int((ver & wrong).sum()), "uncorrected_critical": int((~ver & wrong).sum()),
                             "uncorrected_share_of_served": float((~ver & wrong).mean()),
                             "uncorrected_share_of_requests": float((~ver & wrong).sum() / len(df)),
                             "caught_share_of_wrong": float((ver & wrong).sum() / wrong.sum()),
                             "n_random_part": n_rnd, "estimate": est, "true_rate": true_rate,
                             "estimate_error": None if est is None else est - true_rate,
                             "ci_lo": ci[0], "ci_hi": ci[1],
                             "ci_covers_true": None if est is None else bool(ci[0] <= true_rate <= ci[1])})
    # 1,0'da düzeltme süresi: tepe döneminde biriken doğrulamalar FIFO ↔ öncelikli sırayla erir
    lag = []
    cap = 329.0      # doğrulama worker'ı toplu iş hızı yerine acil worker ölçeği (adım 21: tek worker ~329/sn); gösterge
    for order_name, order in [("fifo", np.arange(n_s))] + [(f"priority_{k}", np.argsort(-v, kind="stable"))
                                                            for k, v in scores.items()]:
        pos = np.empty(n_s)
        pos[order] = np.arange(n_s)
        t = (pos + 1) / cap
        lag.append({"order": order_name, "mean_s_wrong": float(t[wrong].mean()), "p95_s_wrong": float(np.percentile(t[wrong], 95)),
                    "mean_s_all": float(t.mean()), "share_wrong_fixed_in_first_10pct": float((pos[wrong] < 0.1 * n_s).mean())})
    out = pd.DataFrame(rows)
    dirs = out_dirs("dogrulama")
    out.to_csv(dirs["data"] / "step22_verification.csv", index=False)
    pd.DataFrame(lag).to_csv(dirs["data"] / "step22_verification_lag.csv", index=False)
    (dirs["data"] / "step22_verification.json").write_text(json.dumps({"conditions": conditions(ctx.config, {
        "split": "val", "ideal": spec["name"], "n_served": n_s, "true_critical_rate": true_rate,
        "cpu_full_seconds": cpu_full, "nthread": 1, "verify_batch": 500,
        "lag_capacity_per_s": cap, "lag_note": "sunulanların hepsi aynı anda kuyruğa girdi varsayımı; gösterge",
        "model_version": ctx.model.version})}, indent=1, default=float))
    return out


# ======================================================================== model tohumu oynaklığı (K27 #8)
def seeds(config, ideal, seed_list=(43, 44, 45)) -> pd.DataFrame:
    """Her tohum için bütün hat: XGBoost (random_state = tohum, X_fit) → Youden eşiği ve sınır bandı (val) → öznitelik
    sıralaması (IG hedefi bu modelin kararı) → ideal yapılandırmanın ayarlarıyla golden-section + kapı (val) →
    val ve test ölçümü. Sistemin modeli değişmez; tohum modelleri artifacts/step22/seeds/ altında."""
    from app.models.decision import select_band_delta, select_threshold
    from app.models.xgboost_model import XGBModel
    from app.pipeline.preprocessing import build_model_matrices
    from sklearn.metrics import roc_auc_score
    matrices, _, _ = build_model_matrices(config)
    rows = []
    base_ctx = None
    for seed in seed_list:
        f = work_dir(config) / "seeds" / f"seed{seed}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists():
            rows.append(json.loads(f.read_text()))
            continue
        cfg = copy.deepcopy(config)
        cfg.model.random_state = seed
        t0 = time.perf_counter()
        _, X_fit, y_fit = matrices["fit"]
        model = XGBModel.train(X_fit, y_fit, cfg)
        mdir = work_dir(config) / "seeds" / f"model_{seed}"
        mdir.mkdir(parents=True, exist_ok=True)
        model.save(mdir, {"random_state": seed})
        p_val = model.predict_proba(matrices["val"][1])
        thr = select_threshold(matrices["val"][2].to_numpy(), p_val, cfg)
        delta = select_band_delta(p_val, thr, cfg)
        auc = roc_auc_score(matrices["test"][2].to_numpy(), model.predict_proba(matrices["test"][1]))
        ctx = Ctx(config, model=model, threshold=thr, delta=delta, matrices=matrices)
        ctx.work = work_dir(config) / "seeds" / f"art_{seed}"
        ctx.work.mkdir(parents=True, exist_ok=True)
        spec = {**ideal["spec"], "name": f"seed{seed}", "fixed_compare": False}
        r = run_arm(ctx, spec)
        # test (yalnızca rapor): aynı eşik ve kapılarla
        cfg2, trees, scaler, XI, _ = rebuild_arm(ctx, spec, r["t_norm"], r["gates"])
        st, _ = evaluate(ctx, cfg2, trees, r["t_norm"], r["gates"], XI["test"], "test", spec["boundary"], scaler.d,
                         with_kendall=False)
        row = {"seed": seed, "model_version": model.version, "auc_test": float(auc), "decision_threshold": thr,
               "reject_rate_val": float((p_val >= thr).mean()), "features": "|".join(r["features"]),
               "t_accept": r["t_norm"]["accept"], "t_reject": r["t_norm"]["reject"],
               "gate_accept": r["gates"]["accept"], "gate_reject": r["gates"]["reject"],
               "val_served": r["val"]["overall"]["served_rate"],
               "val_critical": r["val"]["overall"]["critical_discrepancy"],
               "val_served_accept": r["val"]["accept"]["served_rate"], "val_served_reject": r["val"]["reject"]["served_rate"],
               "test_served": st["overall"]["served_rate"], "test_critical": st["overall"]["critical_discrepancy"],
               "test_critical_accept": st["accept"]["critical_discrepancy"],
               "test_critical_reject": st["reject"]["critical_discrepancy"],
               "n_centroids": r["n_centroids_total"], "seconds": round(time.perf_counter() - t0, 1)}
        f.write_text(json.dumps(row, indent=1, default=float))
        rows.append(row)
        log.info("[tohum %d] %s", seed, row)
        del ctx
        gc.collect()
    df = pd.DataFrame(rows)
    dirs = out_dirs("model_tohumu")
    df.to_csv(dirs["data"] / "step22_model_seeds.csv", index=False)
    (dirs["data"] / "step22_model_seeds.json").write_text(json.dumps({"conditions": conditions(config, {
        "seeds": list(seed_list), "ideal": ideal["spec"]["name"],
        "note": "seçim (eşik, kapı) her tohumda kendi val'inde; test yalnızca rapor. Tohum 42 = sistemin modeli "
                "(ideal seçim satırı); Linux modeli adım 21 verisinden (platform_belirlenimcilik)"})}, indent=1))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    cmd = (sys.argv[1:] or ["?"])[0]
    fh = logging.FileHandler(work_dir(config) / f"extra_{cmd}.log")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger().addHandler(fh)
    if cmd == "seeds":
        seeds(config, load_ideal(config))
        sys.exit(0)
    ctx = Ctx(config)
    if cmd == "spaces":
        space_methods(ctx)
    elif cmd == "batch":
        batch_speedup(ctx)
    elif cmd == "saturation":
        saturation(ctx, load_ideal(config))
    elif cmd == "epsilon":
        epsilon_sweep(ctx, load_ideal(config))
    elif cmd == "verification":
        verification_sweep(ctx, load_ideal(config))
    else:
        raise SystemExit(f"Bilinmeyen komut: {cmd}")
