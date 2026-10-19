"""Bir indeksin (iki ağaç) bir sorgu kümesi üzerinde ağaç bazında değerlendirilmesi.

Ortak yardımcı: adım 12 (sınıf dengesi), adım 13 (çevrimdışı doğruluk) ve adım 22 (taramalar).
Karşılaştırma modelin kendi açıklamasıyla (shap_true) yapılır; gerçek etiket kullanılmaz (K10).
"""
import numpy as np

from app.core.router import ACCEPT, REJECT, DualTreeRouter
from benchmark.evaluate_metrics import cosine_similarity, top1_match


def evaluate_index(trees: dict, config, d: int, X_index_q: np.ndarray, decisions: np.ndarray,
                   shap_true: np.ndarray, base_value: float, threshold_logit: float) -> dict:
    router = DualTreeRouter(trees[ACCEPT], trees[REJECT], config, d)
    res = router.query_batch(decisions, X_index_q)
    n = len(X_index_q)
    t1 = np.zeros(n, bool)
    cos = np.full(n, np.nan)
    consistent = np.zeros(n, bool)
    for kind in (ACCEPT, REJECT):
        r = np.flatnonzero(res["is_hit"] & (res["tree_kind"] == kind))
        cs = trees[kind].centroid_shap[res["centroid_id"][r]]
        t1[r] = top1_match(cs, shap_true[r])
        cos[r] = cosine_similarity(cs, shap_true[r])
        consistent[r] = ((cs.sum(axis=1) + base_value) >= threshold_logit) == (kind == REJECT)

    def block(mask):
        hit, served = res["is_hit"] & mask, res["is_served"] & mask
        m = mask.sum()
        return {
            "n_queries": int(m),
            "n_centroids": None,
            "hit_rate": round(float(hit.sum() / m), 4) if m else None,
            "served_rate": round(float(served.sum() / m), 4) if m else None,
            "top1_served": round(float(t1[served].mean()), 4) if served.any() else None,
            "critical_discrepancy_served": round(float(1 - t1[served].mean()), 4) if served.any() else None,
            "cosine_served": round(float(np.nanmean(cos[served])), 4) if served.any() else None,
            "top1_hit": round(float(t1[hit].mean()), 4) if hit.any() else None,
            "decision_consistent_share_of_hits": round(float(consistent[hit].mean()), 4) if hit.any() else None,
        }

    out = {"all": block(np.ones(n, bool))}
    for kind in (ACCEPT, REJECT):
        out[kind] = block(res["tree_kind"] == kind)
        out[kind]["n_centroids"] = int(len(trees[kind].centroids))
    out["all"]["n_centroids"] = out[ACCEPT]["n_centroids"] + out[REJECT]["n_centroids"]
    return out
