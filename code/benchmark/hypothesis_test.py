"""Adım 9 — Temel hipotez testi (spec §7.2).

Hipotez: normalize öznitelik uzayında (X_index) birbirine yakın iki başvurunun TreeSHAP
açıklamaları da birbirine yakındır.

İki analiz:
A) Rastgele çiftler (spec §7.2): test kümesinden çiftler; Öklid mesafesi ↔ SHAP kosinüs
   benzerliği için Spearman korelasyonu. Karar sınırına yakın / uzak gruplar AYRI örneklenir
   (her iki nokta da aynı grupta), çünkü saf rastgele seçimde "ikisi de sınıra yakın" çift ~%1'dir.
B) Yerel en-yakın-komşu (ek): her test sorgusu için, KENDİ KARAR AĞACINDAKİ (K-ağacı yönlendirmesi)
   en yakın X_fit kaydı. Mesafe / threshold_real bin'lerine göre açıklama benzerliği. Ham kayıtlar
   kullanıldığından centroid'li sistemin doğruluğu için bir ÜST SINIR verir.

Tüm karşılaştırmalar modelin çıktısı (SHAP, karar) üzerinden; gerçek etiket kullanılmaz (K10).
"""
import json
import logging
import time

import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from app.config import Config, load_config
from benchmark.evaluate_metrics import all_metrics, cosine_similarity, summarize, top1_match
from app.tasks.shap_engine import top1_margin_ratio  # noqa: F401 — kanonik tanım artık app'te (K12)

log = logging.getLogger(__name__)


def pair_distances(X_index: np.ndarray, i: np.ndarray, j: np.ndarray) -> np.ndarray:
    d = X_index[i].astype(np.float64) - X_index[j].astype(np.float64)
    return np.sqrt((d ** 2).sum(axis=1))


def same_partition(X_index: np.ndarray, i: np.ndarray, j: np.ndarray, sentinel: float) -> np.ndarray:
    """İki nokta aynı eksiklik desenine sahip mi? (farklıysa KD-Tree'de asla eşleşemezler, K9)"""
    return ((X_index[i] == sentinel) == (X_index[j] == sentinel)).all(axis=1)


def random_pairs(rng, idx: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    i = rng.choice(idx, n)
    j = rng.choice(idx, n)
    keep = i != j
    return i[keep], j[keep]


def correlation_block(dist, shap_a, shap_b, k) -> dict:
    m = all_metrics(shap_a, shap_b, k=k, with_kendall=False)
    rho_cos, p_cos = spearmanr(dist, m["cosine"])
    rho_rmse, p_rmse = spearmanr(dist, m["rmse"])
    return {
        "n_pairs": int(len(dist)),
        "spearman_distance_vs_cosine": round(float(rho_cos), 4),
        "p_value_cosine": float(p_cos),
        "spearman_distance_vs_rmse": round(float(rho_rmse), 4),
        "p_value_rmse": float(p_rmse),
        "distance_median": round(float(np.median(dist)), 4),
        "summary": summarize(m),
    }


def diagnose_top1(shap_cached: np.ndarray, shap_true: np.ndarray, feature_names: list[str],
                  index_features: list[str], gates: list[float]) -> dict:
    """C) Top-1 isabetsizliğinin kaynağı ve açıklama-marjı kapısı.

    (a) gerçek top-1 neden KD-Tree sütunlarından biri mi?
    (b) gerçek açıklamada ilk iki neden ne kadar yakın?
    (c) kapı: ÖNBELLEKTEKİ açıklamanın marjı ≤ g ise ön açıklama sun — çalışma anında bilinir.
    """
    names = np.array(feature_names)
    match = top1_match(shap_cached, shap_true)
    top1_true = np.abs(shap_true).argmax(axis=1)
    in_index = np.isin(names[top1_true], index_features)
    ratio_true = top1_margin_ratio(shap_true)
    ratio_cached = top1_margin_ratio(shap_cached)

    margin_bins = []
    for lo, hi in ((0.0, 0.5), (0.5, 0.8), (0.8, 0.9), (0.9, 1.0001)):
        s = (ratio_true >= lo) & (ratio_true < hi)
        margin_bins.append({"ratio": [lo, min(hi, 1.0)], "share": round(float(s.mean()), 4),
                            "top1_match": round(float(match[s].mean()), 4) if s.any() else None})
    counts = {}
    for f in names[top1_true]:
        counts[f] = counts.get(f, 0) + 1
    top1_dist = {f: {"share": round(c / len(top1_true), 4), "in_index": f in index_features}
                 for f, c in sorted(counts.items(), key=lambda kv: -kv[1])[:10]}
    ix = [feature_names.index(f) for f in index_features]
    gating = []
    for g in gates:
        s = ratio_cached <= g
        gating.append({"gate": g, "served_share": round(float(s.mean()), 4),
                       "top1_match_served": round(float(match[s].mean()), 4) if s.any() else None,
                       "critical_discrepancy_served": round(float(1 - match[s].mean()), 4) if s.any() else None})
    return {
        "n": int(len(match)),
        "top1_match": round(float(match.mean()), 4),
        "a_true_top1_in_index": {
            "share": round(float(in_index.mean()), 4),
            "top1_match_if_in_index": round(float(match[in_index].mean()), 4),
            "top1_match_if_not_in_index": round(float(match[~in_index].mean()), 4),
        },
        "b_true_margin_bins": margin_bins,
        "top1_feature_distribution": top1_dist,
        "top1_match_within_index_features": round(float(top1_match(shap_cached[:, ix], shap_true[:, ix]).mean()), 4),
        "c_margin_gating": gating,
    }


def stratified_pairs(rng, X_index: np.ndarray, unit: float, edges_rel: list[float],
                     pool_size: int, per_bin: int, chunk: int = 1_000_000):
    """D) Rastgele çift havuzundan, mesafe bin'i başına en fazla per_bin çift.

    Bin içinde seçim rastgeledir; yani bir bin içindeki çiftler, o mesafedeki tüm çiftlerin
    yansız bir örneğidir (B'deki "en yakın komşu" seçim yanlılığı yoktur).
    """
    edges = np.array([0.0] + list(edges_rel) + [np.inf]) * unit
    n_bins = len(edges) - 1
    picked = [[] for _ in range(n_bins)]
    count = lambda k: sum(len(part[0]) for part in picked[k])     # bin k'da toplanan çift sayısı
    n = len(X_index)
    seen = 0
    while seen < pool_size and any(count(k) < per_bin for k in range(n_bins)):
        m = min(chunk, pool_size - seen)
        i, j = rng.integers(0, n, m), rng.integers(0, n, m)
        keep = i != j
        i, j = i[keep], j[keep]
        dist = pair_distances(X_index, i, j)
        b = np.clip(np.searchsorted(edges, dist, side="left") - 1, 0, n_bins - 1)
        b[dist == 0] = 0
        for k in range(n_bins):
            have = count(k)
            if have >= per_bin:
                continue
            sel = np.flatnonzero(b == k)[: per_bin - have]
            if len(sel):
                picked[k].append((i[sel], j[sel], dist[sel]))
        seen += m
    out = []
    for k in range(n_bins):
        if picked[k]:
            ii = np.concatenate([x[0] for x in picked[k]])
            jj = np.concatenate([x[1] for x in picked[k]])
            dd = np.concatenate([x[2] for x in picked[k]])
        else:
            ii = jj = np.empty(0, np.int64); dd = np.empty(0)
        out.append((round(float(edges[k] / unit), 4), round(float(edges[k + 1] / unit), 4), ii, jj, dd))
    return out, seen


def run(config: Config) -> tuple[dict, dict]:
    from app.models.decision import is_near_boundary, load_record
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks.shap_engine import ShapEngine

    h = config.hypothesis
    rng = np.random.default_rng(h.random_seed)
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    record = load_record(config, model.version)
    threshold, delta = record["decision_threshold"], record["band"]["delta"]
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    d = scaler.d
    threshold_real = float(np.sqrt(config.threshold_squared("accept", d)))
    engine = ShapEngine(model, config.shap.backend, nthread=8)   # analiz: duvar saati önemli değil

    # --- test kümesi: olasılık, karar, sınır grubu, SHAP
    X_test = matrices["test"][1]
    p_test = model.predict_proba(X_test)
    rejected_test = p_test >= threshold
    near_test = is_near_boundary(p_test, threshold, delta)
    t0 = time.perf_counter()
    shap_test = engine.explain(X_test)
    log.info("Test SHAP hesaplandı: %s (%.1f s)", shap_test.shape, time.perf_counter() - t0)
    XI_test = X_index["test"]

    # ================= A) rastgele çiftler
    groups = {"all": np.arange(len(X_test)),
              "near_boundary": np.flatnonzero(near_test),
              "far_from_boundary": np.flatnonzero(~near_test)}
    pairs_result, scatter = {}, {}
    for name, idx in groups.items():
        i, j = random_pairs(rng, idx, h.pairs_per_group)
        dist = pair_distances(XI_test, i, j)
        block = correlation_block(dist, shap_test[i], shap_test[j], h.top_k)
        same = same_partition(XI_test, i, j, scaler.sentinel)
        same_dec = rejected_test[i] == rejected_test[j]
        block["share_same_partition"] = round(float(same.mean()), 4)
        block["share_same_decision"] = round(float(same_dec.mean()), 4)
        block["share_within_threshold"] = round(float((dist <= threshold_real).mean()), 4)
        mask = same & same_dec
        if mask.sum() > 30:
            sub = correlation_block(dist[mask], shap_test[i][mask], shap_test[j][mask], h.top_k)
            block["same_partition_and_decision"] = {k: sub[k] for k in
                                                    ("n_pairs", "spearman_distance_vs_cosine",
                                                     "spearman_distance_vs_rmse", "distance_median")}
        pairs_result[name] = block
        scatter[name] = (dist, cosine_similarity(shap_test[i], shap_test[j]))
        log.info("[A] %-18s n=%d  ρ(mesafe, kosinüs)=%.3f  ρ(mesafe, RMSE)=%.3f  eşik içinde=%.4f",
                 name, block["n_pairs"], block["spearman_distance_vs_cosine"],
                 block["spearman_distance_vs_rmse"], block["share_within_threshold"])

    # ================= B) yerel en-yakın-komşu (kendi karar ağacında)
    X_fit, XI_fit = matrices["fit"][1], X_index["fit"]
    rejected_fit = model.predict_proba(X_fit) >= threshold
    q = rng.choice(len(X_test), h.nn_queries, replace=False)
    nn_idx = np.empty(len(q), dtype=np.int64)
    nn_dist = np.empty(len(q))
    for kind, fit_mask in (("accept", ~rejected_fit), ("reject", rejected_fit)):
        fit_rows = np.flatnonzero(fit_mask)
        tree = cKDTree(XI_fit[fit_rows])
        qm = rejected_test[q] == (kind == "reject")
        dist_k, loc = tree.query(XI_test[q[qm]], k=1)
        nn_idx[qm], nn_dist[qm] = fit_rows[loc], dist_k
    shap_nn = engine.explain(X_fit.iloc[nn_idx])
    shap_q = shap_test[q]
    m = all_metrics(shap_nn, shap_q, k=h.top_k, with_kendall=True)
    rel = nn_dist / threshold_real

    edges = [0.0] + list(h.distance_bins_rel) + [np.inf]
    bins = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (rel >= lo) & (rel < hi) if lo > 0 else (rel <= hi)
        if lo > 0:
            sel = (rel > lo) & (rel <= hi)
        if sel.sum() == 0:
            continue
        s = summarize({k: v[sel] for k, v in m.items()})
        bins.append({"rel_distance": [lo, None if np.isinf(hi) else hi],
                     "n": int(sel.sum()),
                     "share": round(float(sel.mean()), 4),
                     **{k: v for k, v in s.items() if k != "n"}})

    within = rel <= 1.0
    def sub_summary(mask):
        return summarize({k: v[mask] for k, v in m.items()}) if mask.sum() else {"n": 0}

    near_q = near_test[q]
    local = {
        "threshold_real": round(threshold_real, 4),
        "n_queries": int(len(q)),
        "share_nn_within_threshold": round(float(within.mean()), 4),
        "spearman_nn_distance_vs_cosine": round(float(spearmanr(nn_dist, m["cosine"])[0]), 4),
        "spearman_nn_distance_vs_top1": round(float(spearmanr(nn_dist, m["top1_match"])[0]), 4),
        "within_threshold": sub_summary(within),
        "beyond_threshold": sub_summary(~within),
        "within_threshold_near_boundary": sub_summary(within & near_q),
        "within_threshold_far_from_boundary": sub_summary(within & ~near_q),
        "within_threshold_by_tree": {
            "accept": sub_summary(within & ~rejected_test[q]),
            "reject": sub_summary(within & rejected_test[q]),
        },
        "by_distance_bin": bins,
    }
    log.info("[B] en yakın komşu eşik içinde: %.3f | eşik içinde top-1=%.3f kosinüs=%.3f | dışında top-1=%.3f",
             local["share_nn_within_threshold"],
             local["within_threshold"].get("top1_match", {}).get("mean", float("nan")),
             local["within_threshold"].get("cosine", {}).get("mean", float("nan")),
             local["beyond_threshold"].get("top1_match", {}).get("mean", float("nan")))

    diag = diagnose_top1(shap_nn[within], shap_q[within], engine.feature_names,
                         scaler.features, list(h.margin_gates))
    log.info("[C] top-1 KD-Tree sütunu: %.3f (isabet %.3f) / değil: %.3f (isabet %.3f)",
             diag["a_true_top1_in_index"]["share"], diag["a_true_top1_in_index"]["top1_match_if_in_index"],
             1 - diag["a_true_top1_in_index"]["share"], diag["a_true_top1_in_index"]["top1_match_if_not_in_index"])
    for gtr in diag["c_margin_gating"]:
        log.info("[C] kapı g=%.1f → sunulan %.3f, top-1 %.3f", gtr["gate"], gtr["served_share"],
                 gtr["top1_match_served"])

    # ================= D) mesafeye göre katmanlı çiftler (test ↔ test)
    rng_d = np.random.default_rng(h.stratified_seed)
    strata, pool_seen = stratified_pairs(rng_d, XI_test, threshold_real, h.stratified_bins_rel,
                                         h.stratified_pool_pairs, h.stratified_per_bin)
    strat_bins, all_i, all_j, all_d = [], [], [], []
    for lo, hi, i, j, dist in strata:
        if len(i) == 0:
            strat_bins.append({"rel_distance": [lo, None if np.isinf(hi) else hi], "n": 0})
            continue
        mm = all_metrics(shap_test[i], shap_test[j], k=h.top_k, with_kendall=False)
        s = summarize(mm)
        sd = rejected_test[i] == rejected_test[j]           # KD-Tree yalnızca aynı karardakileri eşleştirir
        strat_bins.append({
            "rel_distance": [lo, None if np.isinf(hi) else hi], "n": int(len(i)),
            "share_same_decision": round(float(sd.mean()), 4),
            "same_decision": {"n": int(sd.sum()),
                              "top1_match": round(float(mm["top1_match"][sd].mean()), 4) if sd.any() else None,
                              "cosine": round(float(mm["cosine"][sd].mean()), 4) if sd.any() else None},
            "share_same_partition": round(float(same_partition(XI_test, i, j, scaler.sentinel).mean()), 4),
            **{k: v for k, v in s.items() if k != "n"},
        })
        all_i.append(i); all_j.append(j); all_d.append(dist)
    all_i, all_j, all_d = np.concatenate(all_i), np.concatenate(all_j), np.concatenate(all_d)
    cos_all = cosine_similarity(shap_test[all_i], shap_test[all_j])
    t1_all = top1_match(shap_test[all_i], shap_test[all_j])
    same_dec_all = rejected_test[all_i] == rejected_test[all_j]
    stratified = {
        "pool_pairs_drawn": int(pool_seen),
        "per_bin_target": h.stratified_per_bin,
        "spearman_distance_vs_cosine": round(float(spearmanr(all_d, cos_all)[0]), 4),
        "spearman_distance_vs_top1": round(float(spearmanr(all_d, t1_all)[0]), 4),
        "spearman_same_decision_distance_vs_top1": round(float(spearmanr(all_d[same_dec_all], t1_all[same_dec_all])[0]), 4),
        "note": "Her bin eşit ağırlıklı; Spearman değerleri bu katmanlı örnek üzerindedir (popülasyon ağırlıklı değil).",
        "by_distance_bin": strat_bins,
    }
    log.info("[D] havuz=%d çift, ρ(mesafe, kosinüs)=%.3f, ρ(mesafe, top-1)=%.3f",
             pool_seen, stratified["spearman_distance_vs_cosine"], stratified["spearman_distance_vs_top1"])
    for b in strat_bins:
        if b["n"]:
            log.info("[D] %-14s n=%4d  top-1=%.3f  kosinüs=%.3f  aynı karar=%.3f  (aynı kararda top-1=%.3f)",
                     str(b["rel_distance"]), b["n"], b["top1_match"]["mean"], b["cosine"]["mean"],
                     b["share_same_decision"], b["same_decision"]["top1_match"])

    report = {
        "model_version": model.version, "d": d, "features": scaler.features,
        "threshold_normalized": config.kdtree.threshold_normalized, "threshold_real": threshold_real,
        "decision_threshold": threshold, "band_delta_logodds": delta,
        "test_near_boundary_share": round(float(near_test.mean()), 4),
        "A_random_pairs": pairs_result,
        "B_local_nearest_neighbor": local,
        "C_top1_diagnosis": diag,
        "D_stratified_pairs": stratified,
    }
    plot_data = {"scatter": scatter, "nn": (rel, m["cosine"], m["top1_match"], near_q)}
    return report, plot_data


def save_figures(plot_data: dict, report: dict, out_dir) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    titles = {"all": "Tüm test", "near_boundary": "Karar sınırına yakın", "far_from_boundary": "Sınırdan uzak"}
    for ax, (name, (dist, cos)) in zip(axes, plot_data["scatter"].items()):
        ax.hexbin(dist, cos, gridsize=40, cmap="viridis", mincnt=1)
        ax.axvline(report["threshold_real"], color="red", ls="--", lw=1, label="eşik")
        rho = report["A_random_pairs"][name]["spearman_distance_vs_cosine"]
        ax.set_title(f"{titles[name]}  (Spearman ρ = {rho:.3f})")
        ax.set_xlabel("Normalize uzayda Öklid mesafesi")
    axes[0].set_ylabel("SHAP kosinüs benzerliği")
    axes[0].legend(loc="lower left")
    fig.suptitle("A) Rastgele çiftler: öznitelik mesafesi ↔ açıklama benzerliği")
    fig.tight_layout()
    p = out_dir / "step9_random_pairs.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(str(p))

    bins = report["B_local_nearest_neighbor"]["by_distance_bin"]
    labels = [f"≤{b['rel_distance'][1]}" if b["rel_distance"][0] == 0
              else (f">{b['rel_distance'][0]}" if b["rel_distance"][1] is None
                    else f"{b['rel_distance'][0]}–{b['rel_distance'][1]}") for b in bins]
    x = np.arange(len(bins))
    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    ax1.plot(x, [b["top1_match"]["mean"] for b in bins], "o-", label="top-1 isabet")
    ax1.plot(x, [b["top3_overlap"]["mean"] for b in bins], "s-", label="top-3 örtüşme")
    ax1.plot(x, [b["cosine"]["mean"] for b in bins], "^-", label="kosinüs (ort.)")
    ax1.set_xticks(x, labels)
    ax1.set_xlabel("En yakın komşu mesafesi / eşik")
    ax1.set_ylabel("Benzerlik")
    ax1.set_ylim(0, 1.02)
    edge = next((k for k, b in enumerate(bins) if b["rel_distance"][1] is not None
                 and b["rel_distance"][1] >= 1.0), None)
    if edge is not None:
        ax1.axvline(edge + 0.5, color="red", ls="--", lw=1, label="eşik (hit sınırı)")
    ax2 = ax1.twinx()
    ax2.bar(x, [b["share"] for b in bins], alpha=0.15, color="gray")
    ax2.set_ylabel("Sorguların payı (gri)")
    ax1.legend(loc="lower left")
    ax1.set_title("B) Yerel analiz: en yakın X_fit komşusu (kendi karar ağacında)")
    fig.tight_layout()
    p = out_dir / "step9_local_nn.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(str(p))

    # D) katmanlı çiftler + B karşılaştırması
    sb = [b for b in report["D_stratified_pairs"]["by_distance_bin"] if b["n"]]
    mid = lambda b: (b["rel_distance"][0] + (b["rel_distance"][1] or b["rel_distance"][0] * 1.5)) / 2
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot([mid(b) for b in sb], [b["top1_match"]["mean"] for b in sb], "o-", label="D: top-1 (rastgele çift, bin başına eşit)")
    ax.plot([mid(b) for b in sb], [b["cosine"]["mean"] for b in sb], "^-", label="D: kosinüs")
    ax.plot([mid(b) for b in sb], [b["same_decision"]["top1_match"] for b in sb], "o:", label="D: top-1, yalnızca aynı karardaki çiftler")
    ax.plot([mid(b) for b in sb], [b["share_same_decision"] for b in sb], ":", color="gray", label="D: aynı karardaki çift payı")
    bb = [b for b in report["B_local_nearest_neighbor"]["by_distance_bin"] if b["n"] >= 30]
    ax.plot([mid(b) for b in bb], [b["top1_match"]["mean"] for b in bb], "s--", label="B: top-1 (en yakın komşu)")
    ax.axvline(1.0, color="red", ls="--", lw=1, label="eşik")
    ax.set_xscale("log")
    ax.set_xlabel("Mesafe / eşik (log ölçek)")
    ax.set_ylabel("Benzerlik / pay")
    ax.set_ylim(0, 1.02)
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("D) Mesafeye göre katmanlı çiftler: tüm mesafe aralığında açıklama benzerliği")
    fig.tight_layout()
    p = out_dir / "step9_stratified_pairs.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(str(p))
    return paths


def export_results(plot_data: dict, report: dict) -> None:
    """Rapor görselleri için ham veri (results/step09_hipotez_testi/data/; görseller generate_reports step09)."""
    import pandas as pd
    from benchmark.report_style import step_dirs
    d = step_dirs("step09_hipotez_testi")["data"]
    rows = [pd.DataFrame({"group": name, "distance": dist, "cosine": cos})
            for name, (dist, cos) in plot_data["scatter"].items()]
    pd.concat(rows).to_csv(d / "step09_random_pairs.csv.gz", index=False, float_format="%.6g")
    rel, cos, top1, near = plot_data["nn"]
    pd.DataFrame({"rel_distance": rel, "cosine": cos, "top1_match": top1, "near_boundary": near}).to_csv(
        d / "step09_local_nn.csv", index=False, float_format="%.6g")
    (d / "step09_hypothesis_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    report, plot_data = run(config)
    reports_dir = config.path("artifacts_dir") / "reports"
    report["figures"] = save_figures(plot_data, report, reports_dir / "figures")
    out = reports_dir / "step9_hypothesis_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    export_results(plot_data, report)
    log.info("Rapor yazıldı: %s", out)
