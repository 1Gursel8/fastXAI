"""Adım 12 — Sınıf oranı ölçümü ve red ağacını centroid_pool ile genişletmenin etkisi (spec §7 m.10, §1.4).

İki indeks kurulur ve val kümesinde (indekse girmedi) ağaç bazında karşılaştırılır:
  baseline : yalnızca X_fit
  expanded : red ağacına centroid_pool'da modelin REJECTED dediği kayıtlar eklenir (K5)
Spec metrikleri: accept_reject_ratio, hit_rate_gap, centroid_count_gap. Hit artık iki ağaçta da
~%99,5+ olduğundan served_rate_gap ve top1_served_gap da raporlanır.
"""
import json
import logging

import numpy as np

from app.config import load_config
from benchmark.index_eval import evaluate_index

log = logging.getLogger(__name__)


def gaps(ev: dict) -> dict:
    a, r = ev["accept"], ev["reject"]
    return {
        "hit_rate_gap": round(a["hit_rate"] - r["hit_rate"], 4),
        "served_rate_gap": round(a["served_rate"] - r["served_rate"], 4),
        "top1_served_gap": round(a["top1_served"] - r["top1_served"], 4),
        "centroid_count_gap": a["n_centroids"] - r["n_centroids"],
    }


def run(config) -> dict:
    from app.core.index_builder import build, pool_rejects
    from app.models.decision import load_threshold, logit
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks.shap_engine import ShapEngine

    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    engine = ShapEngine(model, config.shap.backend, nthread=8)

    def decisions_of(name):
        return model.predict_proba(matrices[name][1]) >= threshold

    rej = {name: decisions_of(name) for name in ("fit", "val", "centroid_pool")}
    n_acc_fit, n_rej_fit = int((~rej["fit"]).sum()), int(rej["fit"].sum())
    PI, _ = pool_rejects(matrices, model, threshold, X_index)

    X_val = matrices["val"][1]
    shap_val = engine.explain(X_val)
    dec_val = np.where(rej["val"], "REJECTED", "ACCEPTED")
    t_logit = float(logit(threshold))

    results = {}
    for label, expand in (("baseline", False), ("expanded", True)):
        trees, stats = build(config, matrices, model, threshold, scaler, X_index, expand_reject=expand)
        ev = evaluate_index(trees, config, scaler.d, X_index["val"], dec_val, shap_val, engine.base_value, t_logit)
        results[label] = {"eval_val": ev, "gaps": gaps(ev),
                          "reject_tree_points": stats["reject"]["n_points"],
                          "reject_tree_points_from_pool": stats["reject"]["n_points_from_centroid_pool"],
                          "reject_tree_compression": stats["reject"]["compression_ratio"],
                          "reject_tree_singleton_share": stats["reject"]["singleton_share_of_centroids"],
                          "reject_tree_centroid_margin_share_le_gate": stats["reject"]["centroid_margin"]["share_le_gate"]}
        e = ev["reject"]
        log.info("[%s] red ağacı: %d nokta → %d centroid | val: hit %.4f served %.4f top-1 %.4f | farklar %s",
                 label, stats["reject"]["n_points"], e["n_centroids"], e["hit_rate"], e["served_rate"],
                 e["top1_served"], results[label]["gaps"])

    b, x = results["baseline"]["eval_val"]["reject"], results["expanded"]["eval_val"]["reject"]
    return {
        "model_version": model.version,
        "class_ratio": {
            "fit_accept": n_acc_fit, "fit_reject": n_rej_fit,
            "accept_reject_ratio": round(n_acc_fit / n_rej_fit, 4),
            "fit_reject_share": round(n_rej_fit / (n_acc_fit + n_rej_fit), 4),
            "centroid_pool_reject_candidates": int(len(PI)),
            "centroid_pool_size": int(len(matrices["centroid_pool"][1])),
            "val_reject_share": round(float(rej["val"].mean()), 4),
            "true_default_rate_fit": round(float(matrices["fit"][2].mean()), 4),   # yalnızca bağlam (K10)
        },
        "results": results,
        "expansion_effect_on_reject_tree": {
            "delta_centroids": x["n_centroids"] - b["n_centroids"],
            "delta_hit_rate": round(x["hit_rate"] - b["hit_rate"], 4),
            "delta_served_rate": round(x["served_rate"] - b["served_rate"], 4),
            "delta_top1_served": round(x["top1_served"] - b["top1_served"], 4),
            "delta_cosine_served": round(x["cosine_served"] - b["cosine_served"], 4),
        },
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    report = run(config)
    log.info("Sınıf oranı: %s", report["class_ratio"])
    log.info("Genişletmenin red ağacına etkisi: %s", report["expansion_effect_on_reject_tree"])
    out = config.path("artifacts_dir") / "reports" / "step12_class_balance.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
