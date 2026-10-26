"""Adım 11 — Statik indeksin kurulumu (çevrimdışı, bir kez).

  X_fit → modelin kararı → onay / red alt kümeleri
        → her biri için sıralı kümeleme (X_index uzayında)
        → centroid_model_space (K7) → centroid_shap (TreeSHAP, TOPLU, bir kez)
        → centroid_margin (K12) → diske (artifacts/index/)

Çalışma anında TreeSHAP çağrılmaz; bu adım tüm açıklamaları önceden üretir.
"""
import logging
import time

import numpy as np

from app.config import load_config
from app.core.clustering import aggregate_model_space, member_drift, sequential_clustering
from app.core.router import ACCEPT, REJECT, DualTreeRouter, TreeIndex, save_index
from app.tasks.shap_engine import ShapEngine, top1_margin_ratio

log = logging.getLogger(__name__)


def pool_rejects(matrices, model, threshold, X_index, kind: str = REJECT):
    """K5 — Merkez havuzu genişletme adayları: centroid_pool'da MODELİN kararı `kind` olan kayıtlar (varsayılan red;
    adım 22: onay ağacı için ACCEPTED olanlar). Gerçek etiket kullanılmaz; model yeniden eğitilmez. Döner: (X_index, X_model).
    """
    _, X_pool, _ = matrices["centroid_pool"]
    rejected = model.predict_proba(X_pool) >= threshold
    m = rejected if kind == REJECT else ~rejected
    return X_index["centroid_pool"][m], X_pool.to_numpy(np.float32)[m]


def build_tree(config, kind, XI, XM, engine, model, threshold, scaler, thr_sq: float, n_from_pool: int = 0,
               gate: float | None = None) -> tuple[TreeIndex, dict]:
    """Tek ağacın kurulumu: sıralı kümeleme (eşik thr_sq · ölçek²) → centroid_model_space → centroid_shap → marj.

    thr_sq: sorgu eşiği (kareli). Adım 20'deki kayıp fonksiyonu her denenen eşikte bu fonksiyonu çağırır.
    gate: yalnızca istatistik için (None → config'teki kapı).
    """
    binary_mask = np.array([scaler.binary[f] for f in scaler.features])
    cluster_thr_sq = thr_sq * config.clustering.threshold_scale ** 2  # kümeleme eşiği (K14)

    t0 = time.perf_counter()
    centroids, labels, n_members, cpart = sequential_clustering(XI, cluster_thr_sq, binary_mask, scaler.sentinel)
    t_cluster = time.perf_counter() - t0
    C = len(centroids)

    t0 = time.perf_counter()
    model_space = aggregate_model_space(XM, labels, C, config.normalization.centroid_nan_majority)
    t_agg = time.perf_counter() - t0

    t0 = time.perf_counter()
    centroid_shap = engine.explain(model_space)
    t_shap = time.perf_counter() - t0
    margin = top1_margin_ratio(centroid_shap)

    # Kontroller
    # centroid sanal bir profil: model ona üyelerinden farklı bir karar verebilir
    p_c = model.model.get_booster().inplace_predict(model_space)      # P(temerrüt)
    centroid_rejected = p_c >= threshold
    decision_consistent = centroid_rejected == (kind == REJECT)
    drift = member_drift(XI, labels, centroids)
    sizes = np.sort(n_members)[::-1]

    tree = TreeIndex(kind, centroids, centroid_shap, margin, n_members)
    if gate is None:
        c = config.cache
        gate = (getattr(c, f"margin_gate_{kind}") if c.dual_gate else c.margin_gate) if c.margin_gate_enabled else 1.0
    stats = {
        "n_points": int(len(XI)),
        "n_points_from_centroid_pool": int(n_from_pool),
        "n_centroids": int(C),
        "compression_ratio": round(len(XI) / C, 2),
        "n_partitions_used": int(len(np.unique(cpart))),
        "singleton_share_of_centroids": round(float((n_members == 1).mean()), 4),
        "points_in_singletons": round(float(n_members[n_members == 1].sum() / len(XI)), 4),
        "cluster_size": {"max": int(sizes[0]), "p50": float(np.median(n_members)),
                         "p90": float(np.percentile(n_members, 90)), "p99": float(np.percentile(n_members, 99)),
                         "top10": sizes[:10].astype(int).tolist()},
        "points_in_top1pct_clusters": round(float(sizes[: max(1, C // 100)].sum() / len(XI)), 4),
        "member_drift": {
            "share_beyond_threshold": round(float((drift > thr_sq).mean()), 4),
            "p50_rel": round(float(np.sqrt(np.median(drift) / thr_sq)), 4),
            "p99_rel": round(float(np.sqrt(np.percentile(drift, 99) / thr_sq)), 4),
            "max_rel": round(float(np.sqrt(drift.max() / thr_sq)), 4),
        },
        "centroid_decision_consistent_share": round(float(decision_consistent.mean()), 4),
        "members_in_inconsistent_centroids": round(float(n_members[~decision_consistent].sum() / len(XI)), 4),
        "centroid_margin": {
            "p50": round(float(np.median(margin)), 4),
            "gate": gate,
            "share_le_gate": round(float((margin <= gate).mean()), 4),
            "member_weighted_share_le_gate": round(float(n_members[margin <= gate].sum() / len(XI)), 4),
        },
        "model_space_nan_share": round(float(np.isnan(model_space).mean()), 4),
        "seconds": {"clustering": round(t_cluster, 2), "aggregate": round(t_agg, 2), "centroid_shap": round(t_shap, 2)},
        "memory_mb": round((centroids.nbytes + centroid_shap.nbytes + margin.nbytes + n_members.nbytes) / 1e6, 2),
    }
    return tree, stats


def tree_points(config, matrices, model, threshold, X_index, expand_reject: bool | None = None) -> dict:
    """Her ağacın kurulum noktaları: {kind: (X_index, X_model, havuzdan gelen sayı)} — modelin KARARINA göre."""
    _, X_fit, _ = matrices["fit"]
    rejected = model.predict_proba(X_fit) >= threshold
    if expand_reject is None:
        expand_reject = config.centroid_pool.expand_reject
    expand = {REJECT: expand_reject, ACCEPT: bool(getattr(config.centroid_pool, "expand_accept", False))}
    out = {}
    for kind, mask in ((ACCEPT, ~rejected), (REJECT, rejected)):
        XI = X_index["fit"][mask]
        XM = X_fit.to_numpy(np.float32)[mask]
        n_from_pool = 0
        if expand[kind]:
            # spec §1.4: havuz kayıtları kümelemeye normal kayıt gibi, fit'ten SONRA (sabit sıra) girer
            PI, PM = pool_rejects(matrices, model, threshold, X_index, kind)
            XI, XM, n_from_pool = np.concatenate([XI, PI]), np.concatenate([XM, PM]), len(PI)
        out[kind] = (XI, XM, n_from_pool)
    return out


def build(config, matrices, model, threshold, scaler, X_index, shap_nthread: int = 8,
          expand_reject: bool | None = None) -> tuple[dict, dict]:
    """expand_reject: None → config.centroid_pool.expand_reject; True/False → zorla.

    config.kdtree.dynamic_threshold true ise önce golden-section ile eşik (ve o eşikte val'de seçilen kapı)
    bulunur, config bellekte güncellenir ve ağaçlar bu eşikle kurulur (adım 20; seçim stats["dynamic_threshold"]).
    """
    d = scaler.d
    engine = ShapEngine(model, config.shap.backend, nthread=shap_nthread)
    points = tree_points(config, matrices, model, threshold, X_index, expand_reject)
    trees, stats = {}, {}
    dyn = None
    if config.kdtree.dynamic_threshold:
        from app.core.threshold_optimizer import optimize_thresholds_for_build
        dyn = optimize_thresholds_for_build(config, matrices, model, threshold, scaler, X_index, points, engine)
    for kind in (ACCEPT, REJECT):
        XI, XM, n_from_pool = points[kind]
        thr_sq = config.threshold_squared(kind, d)                       # sorgu eşiği
        trees[kind], stats[kind] = build_tree(config, kind, XI, XM, engine, model, threshold, scaler, thr_sq,
                                              n_from_pool)
        s = stats[kind]
        log.info("[%s] %d nokta → %d centroid (sıkıştırma %.1f×), tekil centroid %%%.1f | kümeleme %.1fs, SHAP %.1fs",
                 kind, s["n_points"], s["n_centroids"], s["compression_ratio"], s["singleton_share_of_centroids"] * 100,
                 s["seconds"]["clustering"], s["seconds"]["centroid_shap"])
        log.info("[%s] karar tutarlılığı %%%.1f | marj ≤ kapı: centroid %%%.1f, üye ağırlıklı %%%.1f | eşik dışı kayan üye %%%.2f",
                 kind, s["centroid_decision_consistent_share"] * 100,
                 s["centroid_margin"]["share_le_gate"] * 100,
                 s["centroid_margin"]["member_weighted_share_le_gate"] * 100,
                 s["member_drift"]["share_beyond_threshold"] * 100)
    if dyn is not None:
        stats["dynamic_threshold"] = dyn
    return trees, stats


if __name__ == "__main__":
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)

    t0 = time.perf_counter()
    trees, stats = build(config, matrices, model, threshold, scaler, X_index)
    meta = {
        "model_version": model.version, "d": scaler.d, "features": scaler.features,
        "threshold_squared": {k: config.threshold_squared(k, scaler.d) for k in (ACCEPT, REJECT)},
        "clustering_threshold_scale": config.clustering.threshold_scale,
        "margin_gate_enabled": config.cache.margin_gate_enabled, "dual_gate": config.cache.dual_gate,
        "margin_gate": ({k: getattr(config.cache, f"margin_gate_{k}") for k in (ACCEPT, REJECT)}
                        if config.cache.dual_gate else config.cache.margin_gate),
        "engine": config.engine.selected, "build_seconds": round(time.perf_counter() - t0, 1),
        "source": "fit" + (" + centroid_pool (red, model kararıyla)" if config.centroid_pool.expand_reject else "")
                  + (" + centroid_pool (onay, model kararıyla)" if getattr(config.centroid_pool, "expand_accept", False) else ""),
        "trees": {k: stats[k] for k in (ACCEPT, REJECT)},
    }
    if "dynamic_threshold" in stats:              # adım 20: eşik ve kapı kurulumda seçildi → router bunları kullanır
        meta["dynamic_threshold"] = stats["dynamic_threshold"]

    # Akıl sağlığı kontrolü (val, indekse girmedi): hit ve served oranı — asıl ölçüm adım 13'te (test)
    router = DualTreeRouter(trees[ACCEPT], trees[REJECT], config, scaler.d)
    p_val = model.predict_proba(matrices["val"][1])
    dec_val = np.where(p_val >= threshold, "REJECTED", "ACCEPTED")
    res = router.query_batch(dec_val, X_index["val"])
    meta["val_sanity"] = {"hit_rate": round(float(res["is_hit"].mean()), 4),
                          "served_rate": round(float(res["is_served"].mean()), 4),
                          "by_tree": {k: {"hit_rate": round(float(res["is_hit"][res["tree_kind"] == k].mean()), 4),
                                          "served_rate": round(float(res["is_served"][res["tree_kind"] == k].mean()), 4)}
                                      for k in (ACCEPT, REJECT)}}
    log.info("val (akıl sağlığı): hit %.3f, served %.3f | %s", meta["val_sanity"]["hit_rate"],
             meta["val_sanity"]["served_rate"], meta["val_sanity"]["by_tree"])
    save_index(config, trees, meta)
    log.info("İndeks kaydedildi: %s (%.1f s)", config.path("artifacts_dir") / "index", meta["build_seconds"])
