"""Adım 14 — Belirli örnek başvurularda hız karşılaştırması: Fast-XAI ile önbelleksiz baseline.

Her örnek için aynı başvuru tekrar tekrar işlenir (medyan):
  fastxai  : şu anki sistem (served → önbellek; değilse senkron TreeSHAP)
  baseline : önbellek YOK, her zaman TreeSHAP (force_treeshap=True; yalnızca ölçüm için)
Ayrıca 1.000 başvuruluk karışık iş yükünde (test dağılımı) ortalama yanıt süresi ve adım 15'teki
asenkron mimari için bir PROJEKSİYON hesaplanır (ölçüm değil; adım 15'te ölçülecek).
Yük yoktur: tek istemci, sıralı istekler.
"""
import json
import logging
import math
import time

import numpy as np

from app.config import load_config

log = logging.getLogger(__name__)
REPS = 200


def payload(row):
    """SK_ID_CURR ile indekslenmiş ham satır → API 'features' sözlüğü (TARGET hariç, NaN → None)."""
    return {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
            for k, v in row.drop("TARGET").items()}


def median_ms(fn, reps=REPS):
    ts = []
    for _ in range(reps):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    return round(float(np.median(ts)) * 1e3, 3)


def main() -> dict:
    import pandas as pd
    from app.api.service import build_service
    from app.pipeline.data_loading import load_raw

    config = load_config()
    svc = build_service(config, explain_mode="sync", result_store="memory")   # adım 14 ölçümü (Redis'siz)
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv")
    raw = load_raw(config).set_index("SK_ID_CURR")

    picks = []                                                    # sabit, tekrarlanabilir seçim
    for label, mask in (("served · red", offline.is_served & (offline.tree_kind == "reject")),
                        ("served · onay", offline.is_served & (offline.tree_kind == "accept")),
                        ("kapıdan geçmedi · red", offline.is_hit & ~offline.is_served & (offline.tree_kind == "reject")),
                        ("kapıdan geçmedi · onay", offline.is_hit & ~offline.is_served & (offline.tree_kind == "accept")),
                        ("miss", ~offline.is_hit)):
        rows = offline[mask].head(2)
        picks += [(label, int(r.SK_ID_CURR)) for r in rows.itertuples()]

    examples = []
    for label, sid in picks:
        f = payload(raw.loc[sid])
        for _ in range(20):
            svc.predict_and_explain(f)
            svc.predict_and_explain(f, force_treeshap=True)
        r = svc.predict_and_explain(f)
        fx = median_ms(lambda: svc.predict_and_explain(f))
        bl = median_ms(lambda: svc.predict_and_explain(f, force_treeshap=True))
        # Bileşen düzeyi: aynı başvuru için YALNIZCA KD-Tree araması (+ kapı) ile YALNIZCA TreeSHAP
        x, x_index, _ = svc.transform_row(f)
        kd = median_ms(lambda: svc.router.query(r["decision"], x_index), reps=1000)
        ts = median_ms(lambda: svc.engine.explain(x), reps=REPS)
        examples.append({"case": label, "SK_ID_CURR": sid, "decision": r["decision"],
                         "probability": r["probability"], "path": r["explanation"]["source"],
                         "served_reason": r["explanation"]["served_reason"],
                         "centroid_margin": r["explanation"]["centroid_margin"],
                         "top1": r["explanation"]["top_reasons"][0]["feature"],
                         "fastxai_ms": fx, "baseline_ms": bl, "speedup": round(bl / fx, 2),
                         "kdtree_lookup_ms": kd, "treeshap_ms": ts, "component_speedup": round(ts / kd, 1)})
        log.info("%-24s %d  %-8s | uçtan uca: fastxai %.3f / baseline %.3f ms → %.2f× | bileşen: KD-Tree %.4f / TreeSHAP %.3f ms → %.1f×",
                 label, sid, r["explanation"]["source"], fx, bl, bl / fx, kd, ts, ts / kd)

    # Karışık iş yükü: test kümesinden 1.000 başvuru, gerçek served oranıyla
    ids = offline.SK_ID_CURR.iloc[:1000].tolist()
    P = [payload(raw.loc[i]) for i in ids]
    fx_t, bl_t, is_served = [], [], []
    for f in P:
        t = time.perf_counter(); r = svc.predict_and_explain(f); fx_t.append(time.perf_counter() - t)
        is_served.append(r["explanation"]["source"] == "cache")
        t = time.perf_counter(); svc.predict_and_explain(f, force_treeshap=True); bl_t.append(time.perf_counter() - t)
    fx_a, bl_a, is_served = np.array(fx_t) * 1e3, np.array(bl_t) * 1e3, np.array(is_served)
    served = int(is_served.sum())
    workload = {
        "n": len(P), "served_share": round(served / len(P), 4),
        "fastxai_sync": {"mean_ms": round(float(fx_a.mean()), 3), "p50_ms": round(float(np.median(fx_a)), 3),
                         "p99_ms": round(float(np.percentile(fx_a, 99)), 3)},
        "baseline_sync": {"mean_ms": round(float(bl_a.mean()), 3), "p50_ms": round(float(np.median(bl_a)), 3),
                          "p99_ms": round(float(np.percentile(bl_a, 99)), 3)},
        "total_cpu_ms": {"fastxai_sync": round(float(fx_a.sum()), 1), "baseline_sync": round(float(bl_a.sum()), 1)},
    }
    workload["mean_speedup_sync"] = round(workload["baseline_sync"]["mean_ms"] / workload["fastxai_sync"]["mean_ms"], 2)
    workload["by_path_fastxai_p50_ms"] = {"served": round(float(np.median(fx_a[is_served])), 3),
                                          "not_served": round(float(np.median(fx_a[~is_served])), 3)}
    workload["projection_async_step15"] = {
        "note": "PROJEKSİYON (ölçüm değil): adım 15'te sunulamayan istekler TreeSHAP beklemeden 'pending' döner; "
                "kullanıcının ilk yanıtı her yolda ≈ önbellek yolunun süresi olur. Asıl ölçüm adım 15'te.",
        "first_response_p50_ms_estimate": workload["by_path_fastxai_p50_ms"]["served"],
    }
    return {"reps_per_example": REPS, "note": "tek istemci, sıralı, yük yok; servis düzeyi (HTTP hariç)",
            "examples": examples, "mixed_workload": workload}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    rep = main()
    log.info("Karışık iş yükü: %s", rep["mixed_workload"])
    out = load_config().path("artifacts_dir") / "reports" / "step14_api_examples.json"
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
