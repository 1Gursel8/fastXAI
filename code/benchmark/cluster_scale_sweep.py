"""Kümeleme eşiği ölçeği taraması (adım 11 kararı K14; adım 22'de genişletilecek).

Her clustering.threshold_scale değeri için indeks yeniden kurulur ve val kümesinde (indekse
girmedi, ayar kümesi) ölçülür: centroid sayısı, hit / served oranı, served'de top-1 isabet,
centroid–karar tutarlılığı. Gerçek etiket kullanılmaz (K10); karşılaştırma modelin kendi
açıklamasıyla (shap_true) yapılır.
"""
import json
import logging

import numpy as np

from app.config import load_config
from benchmark.evaluate_metrics import cosine_similarity, top1_match

log = logging.getLogger(__name__)


def run(config, scales):
    from app.core.index_builder import build
    from app.core.router import ACCEPT, REJECT, DualTreeRouter
    from app.models.decision import load_threshold, logit
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks.shap_engine import ShapEngine
    from benchmark.gate_selection import select_gates, tree_gate_curves

    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    engine = ShapEngine(model, config.shap.backend, nthread=8)
    X_val = matrices["val"][1]
    shap_val = engine.explain(X_val)
    decisions = np.where(model.predict_proba(X_val) >= threshold, "REJECTED", "ACCEPTED")
    t_logit = float(logit(threshold))

    gates_before = (config.cache.margin_gate_accept, config.cache.margin_gate_reject)
    rows_out = []
    for scale in scales:
        config.clustering.threshold_scale = scale
        trees, stats = build(config, matrices, model, threshold, scaler, X_index)
        router = DualTreeRouter(trees[ACCEPT], trees[REJECT], config, scaler.d)
        # K15 — adil karşılaştırma: her ölçek için kapı yeniden seçilir (aynı doğruluk hedefi),
        # sonra o ölçekte elde edilen KAPSAM karşılaştırılır. Ölçek marj dağılımını değiştirir.
        sel = select_gates(tree_gate_curves(router, decisions, X_index["val"], shap_val),
                           config.cache.margin_gate_target)
        config.cache.margin_gate_accept, config.cache.margin_gate_reject = sel[ACCEPT]["gate"], sel[REJECT]["gate"]
        res = router.query_batch(decisions, X_index["val"])
        t1 = np.zeros(len(X_val), bool)
        cos = np.full(len(X_val), np.nan)
        consistent = np.zeros(len(X_val), bool)
        for kind in (ACCEPT, REJECT):
            r = np.flatnonzero(res["is_hit"] & (res["tree_kind"] == kind))
            cs = trees[kind].centroid_shap[res["centroid_id"][r]]
            t1[r] = top1_match(cs, shap_val[r])
            cos[r] = cosine_similarity(cs, shap_val[r])
            # centroid'in kendi kararı (Σ SHAP + taban = logit) başvurunun kararıyla aynı mı?
            consistent[r] = ((cs.sum(axis=1) + engine.base_value) >= t_logit) == (kind == REJECT)
        hit, served = res["is_hit"], res["is_served"]
        row = {
            "threshold_scale": scale,
            "selected_gates": {k: sel[k]["gate"] for k in (ACCEPT, REJECT)},
            "n_centroids": {k: stats[k]["n_centroids"] for k in (ACCEPT, REJECT)},
            "compression_ratio": {k: stats[k]["compression_ratio"] for k in (ACCEPT, REJECT)},
            "hit_rate": round(float(hit.mean()), 4),
            "served_rate": round(float(served.mean()), 4),
            "top1_hit": round(float(t1[hit].mean()), 4),
            "top1_served": round(float(t1[served].mean()), 4),
            "critical_discrepancy_served": round(float(1 - t1[served].mean()), 4),
            "cosine_served": round(float(np.nanmean(cos[served])), 4),
            "decision_consistent_share_of_hits": round(float(consistent[hit].mean()), 4),
            "top1_hit_consistent": round(float(t1[hit & consistent].mean()), 4),
            "top1_hit_inconsistent": round(float(t1[hit & ~consistent].mean()), 4) if (hit & ~consistent).any() else None,
            "if_consistency_gate": {"served_rate": round(float((served & consistent).mean()), 4),
                                    "top1_served": round(float(t1[served & consistent].mean()), 4)},
            "by_tree": {k: {"served_rate": round(float(served[res["tree_kind"] == k].mean()), 4),
                            "top1_served": round(float(t1[served & (res["tree_kind"] == k)].mean()), 4)}
                        for k in (ACCEPT, REJECT)},
            "build_seconds": {k: stats[k]["seconds"] for k in (ACCEPT, REJECT)},
            "memory_mb": round(sum(stats[k]["memory_mb"] for k in (ACCEPT, REJECT)), 1),
        }
        rows_out.append(row)
        log.info("ölçek=%.2f  centroid=%d/%d  kapı=%s  hit=%.3f  served=%.3f  top-1 served=%.3f  tutarlı=%.3f",
                 scale, row["n_centroids"][ACCEPT], row["n_centroids"][REJECT], row["selected_gates"], row["hit_rate"],
                 row["served_rate"], row["top1_served"], row["decision_consistent_share_of_hits"])
    config.cache.margin_gate_accept, config.cache.margin_gate_reject = gates_before
    return {"model_version": model.version, "evaluated_on": "val",
            "gate_rule": f"ölçek başına, her ağaçta kritik tutarsızlık ≤ {config.cache.margin_gate_target}",
            "results": rows_out}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    report = run(config, list(config.benchmark.cluster_scale_grid))
    out = config.path("artifacts_dir") / "reports" / "step11_cluster_scale_sweep.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
