"""Adım 10 — KD-Tree motorlarının gerçek veride doğrulanması.

Henüz centroid yok (adım 11); ağaçlar GEÇİCİ olarak ham X_fit kayıtlarıyla, modelin kararına göre
iki ayrı ağaç halinde kurulur. Amaç: (1) motorlar oracle (kaba kuvvet) ile aynı sonucu veriyor mu,
(2) birbirleriyle aynı centroid_id'yi döndürüyor mu (spec: parite), (3) kaba hız/kurulum süreleri.
Asıl üç yönlü hız karşılaştırması adım 19'dadır.
"""
import json
import logging
import time

import numpy as np

from app.config import load_config
from app.core.kdtree_python import BruteForceEngine, PurePythonKDTree, ScipyKDTree

log = logging.getLogger(__name__)


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t


def main(n_queries: int = 2000, n_queries_pure: int = 300, seed: int = 42) -> dict:
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices

    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    thr_sq = config.threshold_squared("accept", scaler.d)
    eps, leaf = config.kdtree.epsilon, config.kdtree.leaf_size

    rej_fit = model.predict_proba(matrices["fit"][1]) >= threshold
    rej_test = model.predict_proba(matrices["test"][1]) >= threshold
    rng = np.random.default_rng(seed)
    q_all = rng.choice(len(X_index["test"]), n_queries, replace=False)

    report = {"model_version": model.version, "d": scaler.d, "threshold_squared": thr_sq,
              "epsilon": eps, "leaf_size": leaf, "note": "Ağaçlar ham X_fit kayıtlarıyla (centroid değil).",
              "trees": {}}
    for kind, fit_mask in (("accept", ~rej_fit), ("reject", rej_fit)):
        pts = X_index["fit"][fit_mask]
        q_idx = q_all[rej_test[q_all] == (kind == "reject")]
        Q = X_index["test"][q_idx]
        engines, build = {}, {}
        for name, cls in (("brute_force", BruteForceEngine), ("scipy", ScipyKDTree),
                          ("python_pure", PurePythonKDTree)):
            engines[name], build[name] = timed(lambda: cls(pts, leaf))
        results, per_query_ms = {}, {}
        for name, eng in engines.items():
            QQ = Q[:n_queries_pure] if name == "python_pure" else Q
            (idx, sq), t = timed(lambda: eng.nearest_batch(QQ, thr_sq, eps))
            results[name] = (idx, sq)
            per_query_ms[name] = round(t / len(QQ) * 1e3, 4)
        oi, os_ = results["brute_force"]
        parity = {}
        for name in ("scipy", "python_pure"):
            i, s = results[name]
            m = len(i)
            parity[name] = {
                "n_queries": int(m),
                "same_index_as_oracle": round(float((i == oi[:m]).mean()), 6),
                "same_distance_as_oracle": round(float(((s == os_[:m]) | (np.isinf(s) & np.isinf(os_[:m]))).mean()), 6),
            }
        pi, ps = results["python_pure"]
        si, ss = results["scipy"]
        m = len(pi)
        tie_queries = 0
        for r in range(min(m, 300)):               # eşitlik sıklığı (kaç sorguda birden fazla en yakın aday var)
            if oi[r] == -1:
                continue
            d_all = ((pts.astype(np.float64) - Q[r].astype(np.float64)) ** 2).sum(axis=1)
            tie_queries += int((np.abs(d_all - os_[r]) < 1e-12).sum() > 1)
        report["trees"][kind] = {
            "n_points": int(len(pts)), "n_queries": int(len(Q)),
            "hit_rate_raw_points": round(float((oi != -1).mean()), 4),
            "build_seconds": {k: round(v, 3) for k, v in build.items()},
            "per_query_ms": per_query_ms,
            "parity_vs_oracle": parity,
            "python_vs_scipy_same_index": round(float((pi == si[:m]).mean()), 6),
            "share_queries_with_tied_nearest_(first300)": round(tie_queries / min(m, 300), 4),
        }
        log.info("[%s] n=%d  hit(ham)=%.4f  parite: scipy=%.4f python=%.4f  ms/sorgu: brute=%.3f scipy=%.3f python=%.3f",
                 kind, len(pts), report["trees"][kind]["hit_rate_raw_points"],
                 parity["scipy"]["same_index_as_oracle"], parity["python_pure"]["same_index_as_oracle"],
                 per_query_ms["brute_force"], per_query_ms["scipy"], per_query_ms["python_pure"])
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    rep = main()
    out = config.path("artifacts_dir") / "reports" / "step10_kdtree_report.json"
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
