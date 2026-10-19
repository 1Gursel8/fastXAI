"""Adım 14 — Tekil istek gecikmesinin aşamalara ayrılması (yük YOK; tek istemci, sıralı istekler).

İki düzey:
  service : HTTP olmadan ExplainService.predict_and_explain (aşama süreleri yanıttan)
  http    : FastAPI TestClient üzerinden (JSON ayrıştırma + doğrulama + yanıt serileştirme dahil)
Yollar ayrı raporlanır: served (önbellek) / computed (senkron TreeSHAP).
Yük altındaki davranış (kuyruk, eşzamanlılık) adım 15–23'te ölçülür.
"""
import json
import logging
import math
import time

import numpy as np
import pandas as pd

from app.config import load_config

log = logging.getLogger(__name__)


def pct(v) -> dict:
    a = np.asarray(v, dtype=float)
    p50, p95, p99 = np.percentile(a, [50, 95, 99])
    return {"n": int(len(a)), "p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3),
            "mean": round(float(a.mean()), 3)}


def main(n: int = 1000) -> dict:
    from fastapi.testclient import TestClient
    from app.api.main import create_app
    from app.api.service import build_service
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits

    config = load_config()
    raw = load_raw(config)
    ids = load_splits(config)["test"].iloc[:n]
    raw = raw[raw["SK_ID_CURR"].isin(ids)].reset_index(drop=True)
    payloads = []
    for _, row in raw.iterrows():
        f = {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
             for k, v in row.drop(["SK_ID_CURR", "TARGET"]).items()}
        payloads.append({"features": f, "application_id": str(int(row["SK_ID_CURR"]))})

    app = create_app(lambda: build_service(load_config(), explain_mode="sync", result_store="memory"))
    with TestClient(app) as client:                               # adım 14 ölçümü: sync + bellek deposu
        svc = client.app.state.service
        for p in payloads[:20]:                                   # ısınma
            svc.predict_and_explain(p["features"])
        stages = {"served": {}, "computed": {}}
        for p in payloads:
            r = svc.predict_and_explain(p["features"])
            path = "served" if r["explanation"]["source"] == "cache" else "computed"
            for k, v in r["timings_ms"].items():
                stages[path].setdefault(k, []).append(v)
        http = {"served": [], "computed": []}
        for p in payloads:
            t0 = time.perf_counter()
            body = client.post("/predict-and-explain", json=p).json()
            dt = (time.perf_counter() - t0) * 1e3
            http["served" if body["explanation"]["source"] == "cache" else "computed"].append(dt)
        health = client.get("/health").json()

    out = {"n_requests": len(payloads), "note": "tek istemci, sıralı istekler, yük yok",
           "service_stages_ms": {path: {k: pct(v) for k, v in d.items()} for path, d in stages.items()},
           "http_total_ms": {path: pct(v) for path, v in http.items() if v},
           "health_after": health}
    s, c = out["service_stages_ms"]["served"], out["service_stages_ms"]["computed"]
    out["summary"] = {
        "served_total_p50_ms": s["total"]["p50"], "computed_total_p50_ms": c["total"]["p50"],
        "speedup_service_p50": round(c["total"]["p50"] / s["total"]["p50"], 2),
        "preprocess_share_of_served_p50": round(s["preprocess"]["p50"] / s["total"]["p50"], 3),
        "speedup_http_p50": round(out["http_total_ms"]["computed"]["p50"] / out["http_total_ms"]["served"]["p50"], 2),
    }
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    rep = main()
    for path, d in rep["service_stages_ms"].items():
        log.info("[servis/%s] %s", path, {k: v["p50"] for k, v in d.items()})
    log.info("[http] %s", {k: (v["p50"], v["p99"]) for k, v in rep["http_total_ms"].items()})
    log.info("Özet: %s", rep["summary"])
    out = load_config().path("artifacts_dir") / "reports" / "step14_api_latency.json"
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
