"""Doğrulama oranının CPU maliyeti ve bedeli (spec: verification_rate taraması; 0.0 kullanıcı isteğiyle).

İki aşamalı modelde önbellekten sunulan (served) her ön açıklama, arka planda başvurunun GERÇEK
TreeSHAP'ıyla doğrulanır (verification_rate = 1.0, varsayılan). Bu betik, oranın düşürülmesinin
(0.0 = hiç doğrulama, ön açıklama doğru kabul edilir) toplam CPU'yu ne kadar azalttığını ve bunun
bedelini — HİÇ DÜZELTİLMEDEN kalan kritik tutarsızlıkları — gerçek ölçümle hesaplar.

CPU muhasebesi (time.process_time, worker başına nthread=1):
  istek yolu      : tüm başvurular için doğrulama + önişleme + karar + KD-Tree (+ served değilse TreeSHAP)
  doğrulama       : served başvuruların rate kadarı için TreeSHAP — tekil VE toplu (spec §4.1) ayrı ölçülür
  baseline        : önbellek yok, her başvuruda TreeSHAP (force_treeshap)
Doğrulamanın kendisi adım 16'da kodlanacak; burada maliyeti ve bedeli önceden ölçülür.
"""
import json
import logging
import math
import time

import numpy as np
import pandas as pd

from app.config import load_config

log = logging.getLogger(__name__)


def cpu(fn):
    t = time.process_time()
    out = fn()
    return out, time.process_time() - t


def main(n: int = 5000) -> dict:
    from app.api.service import build_service
    from app.pipeline.data_loading import load_raw

    config = load_config()
    svc = build_service(config, explain_mode="sync", result_store="memory")   # adım 14 ölçümü (Redis'siz)
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv").head(n)
    raw = load_raw(config).set_index("SK_ID_CURR")
    P = [{k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
          for k, v in raw.loc[int(i)].drop("TARGET").items()} for i in offline.SK_ID_CURR]
    for f in P[:50]:                                                  # ısınma
        svc.predict_and_explain(f); svc.predict_and_explain(f, force_treeshap=True)

    served, xs = np.zeros(len(P), bool), []
    _, cpu_request = cpu(lambda: [served.__setitem__(i, svc.predict_and_explain(f)["explanation"]["source"] == "cache")
                                  for i, f in enumerate(P)])
    _, cpu_baseline = cpu(lambda: [svc.predict_and_explain(f, force_treeshap=True) for f in P])
    X = np.vstack([svc.transform_row(f)[0] for f in P])
    Xs = X[served]
    # doğruluk bilgisi adım 13'ün çevrimdışı sonucundan (aynı başvurular, aynı indeks/kapı)
    assert (offline.is_served.to_numpy() == served).all(), "API ile çevrimdışı sonuç uyuşmuyor"
    wrong = served & (offline.top1_match.to_numpy() == 0)

    rng = np.random.default_rng(config.verification.verification_seed)
    u = rng.random(served.sum())                                      # her oran için iç içe örneklem
    rows = []
    for rate in config.benchmark.verification_rate_grid:
        pick = u < rate
        V = Xs[pick]
        _, cpu_single = cpu(lambda: [svc.engine.explain(V[i:i + 1]) for i in range(len(V))]) if len(V) else (None, 0.0)
        _, cpu_batch = cpu(lambda: svc.engine.explain(V)) if len(V) else (None, 0.0)
        verified = np.zeros(len(P), bool)
        verified[np.flatnonzero(served)[pick]] = True
        undetected = wrong & ~verified
        total_single, total_batch = cpu_request + cpu_single, cpu_request + cpu_batch
        rows.append({
            "verification_rate": rate,
            "n_verified": int(pick.sum()),
            "cpu_s": {"request_path": round(cpu_request, 3), "verification_single": round(cpu_single, 3),
                      "verification_batch": round(cpu_batch, 3),
                      "total_single": round(total_single, 3), "total_batch": round(total_batch, 3)},
            "total_cpu_vs_baseline": {"single": round(total_single / cpu_baseline, 4),
                                      "batch": round(total_batch / cpu_baseline, 4)},
            "cpu_saving_vs_baseline": {"single": round(1 - total_single / cpu_baseline, 4),
                                       "batch": round(1 - total_batch / cpu_baseline, 4)},
            "undetected_critical_discrepancies": int(undetected.sum()),
            "undetected_share_of_requests": round(float(undetected.mean()), 4),
            "undetected_share_of_served": round(float(undetected.sum() / served.sum()), 4),
            "users_with_own_true_explanation": round(float((~served | verified).mean()), 4),
        })
        r = rows[-1]
        log.info("oran=%.2f  doğrulanan=%5d  CPU/baseline: tekil %.3f, toplu %.3f  |  düzeltilmeden kalan "
                 "kritik tutarsızlık: %d (isteklerin %%%.2f)  |  kendi gerçek açıklamasını alan %%%.1f",
                 rate, r["n_verified"], r["total_cpu_vs_baseline"]["single"], r["total_cpu_vs_baseline"]["batch"],
                 r["undetected_critical_discrepancies"], 100 * r["undetected_share_of_requests"],
                 100 * r["users_with_own_true_explanation"])
    return {"n_requests": len(P), "served_share": round(float(served.mean()), 4),
            "critical_discrepancy_served": round(float(wrong.sum() / served.sum()), 4),
            "cpu_baseline_s": round(cpu_baseline, 3), "cpu_request_path_s": round(cpu_request, 3),
            "note": "tek süreç, nthread=1, yük yok; process_time ile CPU süresi",
            "rates": rows}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    rep = main()
    log.info("baseline CPU %.2f s, istek yolu CPU %.2f s, served %%%.1f", rep["cpu_baseline_s"],
             rep["cpu_request_path_s"], 100 * rep["served_share"])
    out = load_config().path("artifacts_dir") / "reports" / "verification_cost.json"
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
