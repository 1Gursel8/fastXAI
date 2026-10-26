"""K15 — Ağaç başına marj kapısının VAL üzerinde seçimi (test kümesi seçimde kullanılmaz).

Kural: her ağaç için, val'de sunulan ön açıklamalardaki kritik tutarsızlığı
cache.margin_gate_target'ı (%25) AŞMAYAN EN BÜYÜK g. İki ağaç birbirinden bağımsızdır: bir ağacın
kapısı yalnızca o ağaca giden sorguları etkiler; bu yüzden iki ayrı tek boyutlu tarama yeterlidir.

Seçilen değerler artifacts/reports/gate_selection.json'a yazılır ve config.yaml'a (cache.
margin_gate_accept / margin_gate_reject) elle işlenir; adım 13 bu tutarlılığı denetler.
"""
import json
import logging

import numpy as np

from app.config import load_config
from app.core.gate_rule import GATE_GRID, gate_curve, rule_from_config, select_gate
from benchmark.evaluate_metrics import top1_match

log = logging.getLogger(__name__)

GRID = GATE_GRID          # K15 kuralı app/core/gate_rule.py'de (adım 20'de taşındı; sayılar aynı)


def tree_gate_curves(router, decisions, X_index_q, shap_true, grid=GRID, eligible=None) -> dict:
    """Her ağaç için g ızgarasında (served_rate, critical_discrepancy) — g kapalıyken de hesaplanır.
    eligible: sunulabilir sorgular (adım 22 sınıra-yakınlık kapısı: sınıra yakınlar False); None → hepsi."""
    from app.core.router import TREE_KINDS
    res = router.query_batch(decisions, X_index_q)
    curves = {}
    for kind in TREE_KINDS:
        rows = np.flatnonzero(res["tree_kind"] == kind)
        hit = res["is_hit"][rows]
        if eligible is not None:
            hit = hit & eligible[rows]
        cid = res["centroid_id"][rows]
        t1 = np.zeros(len(rows), bool)
        t1[hit] = top1_match(router.index[kind].centroid_shap[cid[hit]], shap_true[rows[hit]])
        curves[kind] = {"n_queries": int(len(rows)), "points": gate_curve(hit, res["centroid_margin"][rows], t1, grid)}
    return curves


def select_gates(curves: dict, target: float, rule: str = "point", confidence: float = 0.95) -> dict:
    """Her ağaç için kritik tutarsızlığı hedefi aşmayan en büyük g (rule: K27 #2 güvenlik payı)."""
    out = {}
    for kind, c in curves.items():
        best = select_gate(c["points"], target, rule, confidence)
        if best is None:
            raise ValueError(f"{kind}: hedef {target} hiçbir g ile sağlanamıyor")
        out[kind] = {"gate": best["gate"], "served_rate": best["served_rate"],
                     "critical_discrepancy": best["critical_discrepancy"], "n_queries": c["n_queries"]}
    total = sum(v["n_queries"] for v in out.values())
    served = sum(v["served_rate"] * v["n_queries"] for v in out.values())
    wrong = sum(v["critical_discrepancy"] * v["served_rate"] * v["n_queries"] for v in out.values())
    out["overall"] = {"served_rate": round(served / total, 4), "critical_discrepancy": round(wrong / served, 4)}
    return out


def evaluate_split(config, split: str):
    from app.core.router import load_router
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.tasks.shap_engine import ShapEngine

    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    threshold = load_threshold(config, model.version)
    X_index, _ = build_index_matrices(config, matrices, model.version)
    router = load_router(config, model.version)
    X = matrices[split][1]
    p = model.predict_proba(X)
    decisions = np.where(p >= threshold, "REJECTED", "ACCEPTED")
    shap_true = ShapEngine(model, config.shap.backend, nthread=8).explain(X)
    eligible = None
    if getattr(config.cache, "boundary_gate", False):
        from app.models.decision import is_near_boundary, load_record
        eligible = ~is_near_boundary(p, threshold, load_record(config, model.version)["band"]["delta"])
    return tree_gate_curves(router, decisions, X_index[split], shap_true, eligible=eligible), model.version


def compare_single_vs_dual(config, target: float) -> dict:
    """Tek g ile ağaç başına g'nin adil karşılaştırması: hepsi VAL'de seçilir, TEST'te ölçülür.

    Varyantlar:
      single_overall : tek g; TOPLAM kritik tutarsızlık ≤ hedef olan en büyük g
      single_strict  : tek g; HER İKİ ağaçta da ≤ hedef olan en büyük g
      dual           : ağaç başına g; her ağaçta ≤ hedef olan en büyük g (K15)
    """
    curves = {s: evaluate_split(config, s)[0] for s in ("val", "test")}
    grid = [p["gate"] for p in curves["val"]["accept"]["points"]]

    def at(split, g_acc, g_rej):
        c = curves[split]
        pa = next(p for p in c["accept"]["points"] if p["gate"] == g_acc)
        pr = next(p for p in c["reject"]["points"] if p["gate"] == g_rej)
        na, nr = c["accept"]["n_queries"], c["reject"]["n_queries"]
        sa, sr = pa["n_served"], pr["n_served"]
        wrong = (pa["critical_discrepancy"] or 0) * sa + (pr["critical_discrepancy"] or 0) * sr
        return {"gate": {"accept": g_acc, "reject": g_rej},
                "served_rate": round((sa + sr) / (na + nr), 4),
                "critical_discrepancy": round(wrong / (sa + sr), 4) if sa + sr else None,
                "accept": {"served_rate": pa["served_rate"], "critical_discrepancy": pa["critical_discrepancy"]},
                "reject": {"served_rate": pr["served_rate"], "critical_discrepancy": pr["critical_discrepancy"]}}

    ok_overall = [g for g in grid if (at("val", g, g)["critical_discrepancy"] or 1) <= target]
    ok_strict = [g for g in grid if all((at("val", g, g)[k]["critical_discrepancy"] or 1) <= target
                                        for k in ("accept", "reject"))]
    dual = select_gates(curves["val"], target, *rule_from_config(config))
    variants = {"single_overall": (max(ok_overall),) * 2, "single_strict": (max(ok_strict),) * 2,
                "dual": (dual["accept"]["gate"], dual["reject"]["gate"])}
    return {"target": target, "selected_on": "val",
            "variants": {name: {"val": at("val", *g), "test": at("test", *g)} for name, g in variants.items()}}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    curves, version = evaluate_split(config, "val")
    sel = select_gates(curves, config.cache.margin_gate_target, *rule_from_config(config))
    for kind in ("accept", "reject"):
        log.info("[%s] seçilen g=%.2f → served %.4f, kritik tutarsızlık %.4f (val)", kind,
                 sel[kind]["gate"], sel[kind]["served_rate"], sel[kind]["critical_discrepancy"])
    log.info("Toplam (val): %s", sel["overall"])
    out = config.path("artifacts_dir") / "reports" / "gate_selection.json"
    out.write_text(json.dumps({"model_version": version, "selected_on": "val",
                               "target": config.cache.margin_gate_target, "rule": list(rule_from_config(config)),
                               "selected": sel,
                               "curves": curves}, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Yazıldı: %s — config.cache.margin_gate_accept/reject değerlerini buna göre güncelleyin", out)
    cmp = compare_single_vs_dual(config, config.cache.margin_gate_target)
    for name, v in cmp["variants"].items():
        log.info("[%s] kapı=%s | val: served %.4f tutarsızlık %.4f | test: served %.4f tutarsızlık %.4f "
                 "(onay %.4f / red %.4f)", name, v["val"]["gate"], v["val"]["served_rate"], v["val"]["critical_discrepancy"],
                 v["test"]["served_rate"], v["test"]["critical_discrepancy"],
                 v["test"]["accept"]["critical_discrepancy"], v["test"]["reject"]["critical_discrepancy"])
    (config.path("artifacts_dir") / "reports" / "gate_single_vs_dual.json").write_text(
        json.dumps(cmp, indent=2, ensure_ascii=False), encoding="utf-8")

