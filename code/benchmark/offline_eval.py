"""Adım 13 — Çevrimdışı doğruluk ölçümü: statik indeksin X_test üzerindeki başarımı (spec §7).

X_test indekse, modele, eşiğe ve hiçbir fit işlemine girmedi. Her test başvurusu:
  model → karar → kendi ağacı → en yakın centroid (eşik içinde mi?) → marj kapısı → ön açıklama
Ön açıklama (centroid_shap = shap_approx), başvurunun GERÇEK TreeSHAP açıklamasıyla (shap_true)
karşılaştırılır. Gerçek etiket kullanılmaz (K10).

Bağlam için iki referans:
- şans düzeyi: top-1 nedenlerin dağılımından Σ pᵢ² (rastgele eşleşmede top-1 isabet beklentisi)
- basit önbellek: her ağaç için TEK bir açıklama (ağacın tüm centroid'lerinin üye ağırlıklı
  ortalama SHAP'ı) sunulsaydı ne olurdu — KD-Tree'nin katkısını gösterir.

Kapı (K15): ağaç başına ayrı g, VAL üzerinde seçildi (benchmark/gate_selection.py); test kümesi
seçimde kullanılmaz. Betik, config'deki kapıların gate_selection.json ile tutarlı olduğunu denetler.
Test üzerindeki ağaç başına kapı eğrileri YALNIZCA bilgi amaçlı raporlanır.
"""
import json
import logging
import time

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

from app.config import load_config
from benchmark.evaluate_metrics import cosine_similarity, ordered_topk, rmse, top1_match, topk_overlap

log = logging.getLogger(__name__)


def summarize_rows(df: pd.DataFrame, mask) -> dict:
    s = df[mask]
    if len(s) == 0:
        return {"n": 0}
    return {
        "n": int(len(s)),
        "top1_match": round(float(s["top1_match"].mean()), 4),
        "critical_discrepancy_rate": round(float(1 - s["top1_match"].mean()), 4),
        "discrepancy_rate": round(float(s["any_top3_change"].mean()), 4),
        "top3_overlap": round(float(s["top3_overlap"].mean()), 4),
        "kendall_tau": round(float(s["kendall_tau"].mean()), 4),
        "cosine": round(float(s["cosine"].mean()), 4),
        "rmse": round(float(s["rmse"].mean()), 4),
    }


def run(config, split: str = "test") -> tuple[dict, pd.DataFrame]:
    """split: 'test' (nihai ölçüm) ya da 'centroid_pool' (ek bağımsız tekrar; genişletmesiz indeksle)."""
    from app.core.router import ACCEPT, REJECT, load_router
    from app.models.decision import is_near_boundary, load_record
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.normalization import build_index_matrices
    from app.pipeline.preprocessing import build_model_matrices
    from app.pipeline.splitting import load_splits
    from app.tasks.shap_engine import ShapEngine, top1_margin_ratio

    k = config.hypothesis.top_k
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))
    record = load_record(config, model.version)
    threshold, delta = record["decision_threshold"], record["band"]["delta"]
    X_index, scaler = build_index_matrices(config, matrices, model.version)
    router = load_router(config, model.version)
    meta = json.loads((config.path("artifacts_dir") / "index" / "index_meta.json").read_text())

    # Kapı seçimi val'den mi? (K15)
    sel_path = config.path("artifacts_dir") / "reports" / "gate_selection.json"
    sel = json.loads(sel_path.read_text())
    assert sel["selected_on"] == "val" and sel["model_version"] == model.version
    for k_ in (ACCEPT, REJECT):
        if abs(getattr(config.cache, f"margin_gate_{k_}") - sel["selected"][k_]["gate"]) > 1e-9:
            raise SystemExit(f"config.cache.margin_gate_{k_} ≠ val seçimi ({sel['selected'][k_]['gate']})")

    # Sızıntı denetimi: indeks yalnızca fit'ten; test fit/havuz ile kesişmiyor
    splits = load_splits(config)
    assert meta["source"].startswith("fit")
    assert split in ("test", "centroid_pool")
    if split == "centroid_pool":                  # havuz hem indekste hem sorguda olamaz (K5)
        assert "centroid_pool" not in meta["source"], "İndeks centroid_pool ile genişletilmiş; havuz sorgu olamaz"
    assert not set(splits[split]) & set(splits["fit"])
    if split == "centroid_pool" and meta.get("trees", {}).get("reject", {}).get("n_points_from_centroid_pool", 0):
        raise SystemExit("İndeks centroid_pool ile genişletilmiş; havuz sorgu olarak kullanılamaz")

    ids, X_test, _ = matrices[split]
    p = model.predict_proba(X_test)
    rejected = p >= threshold
    decisions = np.where(rejected, "REJECTED", "ACCEPTED")
    near = is_near_boundary(p, threshold, delta)
    engine = ShapEngine(model, config.shap.backend, nthread=8)
    t0 = time.perf_counter()
    shap_true = engine.explain(X_test)
    log.info("Test SHAP (ground truth): %s, %.1f s", shap_true.shape, time.perf_counter() - t0)

    res = router.query_batch(decisions, X_index[split])
    if getattr(config.cache, "boundary_gate", False):     # adım 22: sınıra yakın başvuruya ön açıklama yok (servisle aynı)
        res["is_served"] = res["is_served"] & ~near
    n = len(X_test)
    shap_approx = np.full_like(shap_true, np.nan)
    for kind in (ACCEPT, REJECT):
        r = np.flatnonzero(res["is_hit"] & (res["tree_kind"] == kind))
        shap_approx[r] = router.index[kind].centroid_shap[res["centroid_id"][r]]
    hit = res["is_hit"]

    df = pd.DataFrame({
        "SK_ID_CURR": ids.to_numpy(), "probability": p, "decision": decisions,
        "tree_kind": res["tree_kind"], "near_boundary": near,
        "is_hit": hit, "is_served": res["is_served"], "centroid_id": res["centroid_id"],
        "rel_distance": np.sqrt(res["squared_distance"] / np.array([router.threshold_squared[t] for t in res["tree_kind"]])),
        "centroid_margin": res["centroid_margin"],
        "true_margin": top1_margin_ratio(shap_true),
    })
    a, b = shap_approx[hit], shap_true[hit]
    cols = {"top1_match": top1_match(a, b), "top3_overlap": topk_overlap(a, b, k),
            "any_top3_change": (ordered_topk(a, k) != ordered_topk(b, k)).any(axis=1),
            "cosine": cosine_similarity(a, b), "rmse": rmse(a, b)}
    tau = np.empty(hit.sum())
    for i, (x, y) in enumerate(zip(np.abs(a), np.abs(b))):
        t, _ = kendalltau(x, y)
        tau[i] = 0.0 if np.isnan(t) else t
    cols["kendall_tau"] = tau
    for c, v in cols.items():
        arr = np.full(n, np.nan)                 # miss satırlarında NaN; oran metrikleri 0/1 float
        arr[hit] = np.asarray(v, dtype=float)
        df[c] = arr

    served = df["is_served"].to_numpy()
    report = {
        "model_version": model.version, "split": split, "n_queries": n, "d": scaler.d,
        "index": {"source": meta["source"], "n_centroids": {k_: int(len(router.index[k_].centroids)) for k_ in (ACCEPT, REJECT)},
                  "clustering_threshold_scale": meta.get("clustering_threshold_scale"),
                  "margin_gate": {k_: router.gate_for(k_) for k_ in (ACCEPT, REJECT)},
                  "margin_gate_selected_on": "val",
                  # aramayı yapan motor (indeks kurulurken config'teki motor meta["engine"]'de; adım 19'dan sonra farklı olabilir)
                  "engine": router.trees[ACCEPT].name, "engine_at_index_build": meta["engine"]},
        "rates": {
            "hit_rate": round(float(hit.mean()), 4),
            "served_rate": round(float(served.mean()), 4),
            "hit_but_gated_rate": round(float((hit & ~served).mean()), 4),
            "miss_rate": round(float((~hit).mean()), 4),
        },
        "served": summarize_rows(df, served),
        "hit_all": summarize_rows(df, hit),
        "hit_not_served": summarize_rows(df, hit & ~served),
        "by_tree": {t: {"n_queries": int((df["tree_kind"] == t).sum()),
                        "hit_rate": round(float(hit[df["tree_kind"] == t].mean()), 4),
                        "served_rate": round(float(served[df["tree_kind"] == t].mean()), 4),
                        "served": summarize_rows(df, served & (df["tree_kind"] == t).to_numpy())}
                    for t in (ACCEPT, REJECT)},
        "by_boundary": {name: {"n_queries": int(m.sum()),
                               "served_rate": round(float(served[m].mean()), 4),
                               "served": summarize_rows(df, served & m)}
                        for name, m in (("near_boundary", near), ("far_from_boundary", ~near))},
    }

    # Kapı eğrileri (test, ağaç başına): SEÇİM YAPILMAZ, yalnızca bilgi amaçlı
    from benchmark.gate_selection import tree_gate_curves
    grid = np.round(np.arange(0.30, 1.0001, 0.05), 2)
    tc = tree_gate_curves(router, decisions, X_index[split], shap_true, grid)
    report["margin_gate_curves_test"] = tc
    report["val_selection"] = sel["selected"]

    # Mesafe bin'leri (served)
    bins = []
    rd = df["rel_distance"].to_numpy()
    for lo, hi in ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0000001)):
        m = served & (rd > lo) & (rd <= hi) if lo > 0 else served & (rd <= hi)
        bins.append({"rel_distance": [lo, min(hi, 1.0)], "share_of_served": round(float(m.sum() / served.sum()), 4),
                     **summarize_rows(df, m)})
    report["served_by_distance"] = bins

    # Referanslar
    vc = pd.Series(np.abs(shap_true).argmax(axis=1)).value_counts(normalize=True)
    report["reference"] = {"chance_top1": round(float((vc ** 2).sum()), 4)}
    naive = {}
    for kind in (ACCEPT, REJECT):
        t = router.index[kind]
        w = t.n_members / t.n_members.sum()
        mean_shap = (t.centroid_shap * w[:, None]).sum(axis=0, dtype=np.float64).astype(np.float32)
        rows = np.flatnonzero(df["tree_kind"].to_numpy() == kind)
        naive[kind] = top1_match(np.tile(mean_shap, (len(rows), 1)), shap_true[rows])
    allnaive = np.concatenate([naive[ACCEPT], naive[REJECT]])
    report["reference"]["naive_single_explanation_per_tree_top1"] = round(float(allnaive.mean()), 4)

    # Tekil sorgu gecikmesi (yönlendirici yolu, scipy motoru) — asıl hız ölçümü adım 19
    lat = []
    q = X_index[split]
    for i in range(2000):
        t0 = time.perf_counter()
        router.query(decisions[i], q[i])
        lat.append(time.perf_counter() - t0)
    p50, p95, p99 = np.percentile(np.array(lat) * 1e3, [50, 95, 99])
    report["router_single_query_ms"] = {"p50": round(p50, 4), "p95": round(p95, 4), "p99": round(p99, 4)}
    return report, df


def save_figure(report: dict, out_dir, split: str = "test"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    names = {"accept": "Onay ağacı", "reject": "Red ağacı"}
    for kind, c in report["margin_gate_curves_test"].items():
        pts = [p for p in c["points"] if p["critical_discrepancy"] is not None]
        ax.plot([p["served_rate"] for p in pts], [p["critical_discrepancy"] for p in pts], "o-", ms=3, label=names[kind])
        g = report["index"]["margin_gate"][kind]
        ax.scatter([report["by_tree"][kind]["served_rate"]], [report["by_tree"][kind]["served"]["critical_discrepancy_rate"]],
                   s=80, marker="*", zorder=5)
        ax.annotate(f"seçilen g={g} (val)", (report["by_tree"][kind]["served_rate"],
                    report["by_tree"][kind]["served"]["critical_discrepancy_rate"]), textcoords="offset points",
                    xytext=(6, -12), fontsize=8)
    ax.axhline(0.25, color="red", ls="--", lw=1, label="hedef %25 (val'de seçim ölçütü)")
    ax.set_xlabel("Ön açıklama sunulan sorgu oranı (ağaç içinde)")
    ax.set_ylabel("Kritik tutarsızlık (sunulanlarda)")
    ax.set_title(f"{split}: ağaç başına marj kapısı eğrileri (seçim val'de yapıldı)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"step13_gate_curve_{split}.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    return str(p)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    import sys
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    report, df = run(config, split)
    rdir = config.path("artifacts_dir") / "reports"
    suffix = "" if split == "test" else f"_{split}"
    df.to_csv(rdir / f"results_offline_{split}.csv", index=False)
    report["figure"] = save_figure(report, rdir / "figures", split)
    (rdir / f"step13_offline_eval{suffix}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Oranlar: %s", report["rates"])
    log.info("Served: %s", report["served"])
    log.info("Ağaç bazında: %s", {t: (v["served_rate"], v["served"]["top1_match"]) for t, v in report["by_tree"].items()})
    log.info("Sınır: %s", {t: (v["served_rate"], v["served"]["top1_match"]) for t, v in report["by_boundary"].items()})
    log.info("Kapılar (val seçimi): %s", report["index"]["margin_gate"])
    log.info("Referans: %s | yönlendirici tekil sorgu: %s", report["reference"], report["router_single_query_ms"])
