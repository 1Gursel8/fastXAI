"""Adım 15 — Asenkron akışın uçtan uca ölçümü (gerçek Redis + gerçek Celery worker'ları).

Önce:  python -m app.tasks.redis_local start  ve  python -m app.tasks.workers_local start --no-dispatch (adım 15 koşulu: Beat yok)
Çalıştırma: .venv/bin/python -m benchmark.async_check

Ölçülenler (servis düzeyi, HTTP hariç; tek istemci; istemci + API + worker'lar AYNI makinede):
  1. yüksüz: her pending isteğin sonucu gelmeden sonrakine geçilmez → saf tamamlanma süresi
  2. patlama: N istek arka arkaya → kuyruk birikir; yanıt süresi ve tamamlanma süresi dağılımı
  3. sync karşılaştırma: aynı istekler adım 14 davranışıyla (TreeSHAP istekte)
  4. doğruluk: worker'ın hesapladığı SHAP = süreç içi TreeSHAP (bit düzeyinde); karar/served = adım 13
  5. mesaj boyutu (msgpack ↔ JSON), bellek (worker RSS, broker kayıt başına), dedup
Dedup ölçümlerde KAPALI (aynı başvuru tekrar gelmesin diye her istek farklı; yine de kapatılır).
Yük profili (tepe/durgunluk) ve eşzamanlı istemciler adım 22–23'te.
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
    if len(a) == 0:
        return {"n": 0}
    p50, p95, p99 = np.percentile(a, [50, 95, 99])
    return {"n": int(len(a)), "p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3),
            "mean": round(float(a.mean()), 3), "max": round(float(a.max()), 3)}


def payloads_from_test(config, n: int):
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits
    raw = load_raw(config)
    ids = load_splits(config)["test"].iloc[:n]
    raw = raw[raw["SK_ID_CURR"].isin(ids)].reset_index(drop=True)
    out = []
    for _, row in raw.iterrows():
        f = {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
             for k, v in row.drop(["SK_ID_CURR", "TARGET"]).items()}
        out.append((int(row["SK_ID_CURR"]), f))
    return out


def wait_final(svc, rids, timeout: float, poll: float = 0.02) -> dict:
    pending, done = set(rids), {}
    deadline = time.time() + timeout
    while pending and time.time() < deadline:
        for r in list(pending):
            rec = svc.store.get(r)
            if rec and rec["final"] is not None:
                done[r] = rec
                pending.discard(r)
        if pending:
            time.sleep(poll)
    return done


def run_requests(svc, payloads, paced: bool, sample_depth_every: int = 50):
    rows, depth = [], []
    for i, (sid, f) in enumerate(payloads):
        t = time.perf_counter()
        body = svc.predict_and_explain(f, application_id=str(sid))
        wall = (time.perf_counter() - t) * 1e3
        rows.append({"SK_ID_CURR": sid, "request_id": body["request_id"], "stage": body["explanation"]["stage"],
                     "decision": body["decision"], "probability": body["probability"],
                     "centroid_id": body["explanation"]["centroid_id"], "wall_ms": wall, **{
                         f"t_{k}": v for k, v in body["timings_ms"].items()}})
        if paced and body["explanation"]["stage"] == "pending":
            wait_final(svc, [body["request_id"]], timeout=30, poll=0.0005)
        if i % sample_depth_every == 0:
            depth.append(int(svc.store.r.llen(svc.config.queues.urgent_name)))
    return pd.DataFrame(rows), depth


def completion_stats(svc, df: pd.DataFrame, timeout: float) -> tuple[dict, dict]:
    pend = df[df.stage == "pending"]
    done = wait_final(svc, pend.request_id.tolist(), timeout=timeout)
    comp, qwait, tshap, workers = [], [], [], {}
    for r, rec in done.items():
        fin, req = rec["final"], rec["request"]
        comp.append((fin["completed_at"] - req["created_at"]) * 1e3)
        qwait.append(fin["timings_ms"]["queue_wait"])
        tshap.append(fin["timings_ms"]["treeshap"])
        workers[fin["worker"]] = workers.get(fin["worker"], 0) + 1
    return {"n_pending": int(len(pend)), "n_completed": len(done), "completion_ms": pct(comp),
            "queue_wait_ms": pct(qwait), "worker_treeshap_ms": pct(tshap)}, done


def main(n_paced: int = 300, n_burst: int = 2000, tag: str | None = None) -> dict:
    import psutil

    from app.api.service import build_service
    from app.tasks import redis_local, workers_local
    from app.tasks.serialization import packb, shap_message

    config = load_config()
    config.redis.dedup_enabled = False
    st = redis_local.status(config)
    if not all(v["running"] for v in st.values()):
        raise SystemExit("Redis çalışmıyor: python -m app.tasks.redis_local start")
    workers = [w for w in workers_local.status(config) if w["alive"]]
    if not workers:
        raise SystemExit("worker yok: python -m app.tasks.workers_local start --no-dispatch")
    svc = build_service(config)
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    P = payloads_from_test(config, n_paced + n_burst + 50)
    warm, paced_p, burst_p = P[:50], P[50:50 + n_paced], P[50 + n_paced:]
    run_requests(svc, warm, paced=True)
    used0 = int(svc.store.r.info("memory")["used_memory"])

    # 1) yüksüz
    df_paced, _ = run_requests(svc, paced_p, paced=True)
    comp_paced, _ = completion_stats(svc, df_paced, timeout=30)

    # 2) patlama
    t0 = time.time()
    df_burst, depth = run_requests(svc, burst_p, paced=False)
    t_send = time.time() - t0
    comp_burst, done_burst = completion_stats(svc, df_burst, timeout=120)
    t_drain = max(rec["final"]["completed_at"] for rec in done_burst.values()) - t0 if done_burst else None
    used1 = int(svc.store.r.info("memory")["used_memory"])
    n_records = len(paced_p) + len(burst_p)

    # 3) sync karşılaştırma (aynı patlama istekleri)
    sync = build_service(load_config(), explain_mode="sync", result_store="memory")
    sync_rows = []
    for sid, f in burst_p:
        t = time.perf_counter()
        b = sync.predict_and_explain(f)
        sync_rows.append({"stage": b["explanation"]["stage"], "wall_ms": (time.perf_counter() - t) * 1e3})
    df_sync = pd.DataFrame(sync_rows)

    # 4) doğruluk
    exact, mism = 0, 0
    x_of = {rid: f for (_, f), rid in zip(burst_p, df_burst.request_id)}
    for rid, rec in done_burst.items():
        x, _, _ = sync.transform_row(x_of[rid])
        ref = sync.engine.explain(x)[0].tobytes()
        if rec["final"]["shap"] == ref:
            exact += 1
        else:
            mism += 1
    allrows = pd.concat([df_paced, df_burst])
    off = offline.loc[allrows.SK_ID_CURR]
    parity = {
        "decision_equal": float((allrows.decision.values == off.decision.values).mean()),
        "probability_max_abs_diff": float(np.abs(allrows.probability.values - off.probability.values).max()),
        "served_equal": float(((allrows.stage == "preliminary").values == off.is_served.values).mean()),
        "worker_shap_bit_exact": exact, "worker_shap_mismatch": mism,
    }

    # 5) mesaj boyutu, bellek, dedup
    x0, _, _ = sync.transform_row(burst_p[0][1])
    msg = shap_message("00000000-0000-0000-0000-000000000000", x0[0], svc.model_version, "accept", time.time())
    as_json = json.dumps({**msg, "x_model": [None if math.isnan(v) else float(v) for v in x0[0]], "preliminary_shap": None})
    rss = {}
    for w in workers:
        try:
            rss[w["name"]] = round(psutil.Process(w["pid"]).memory_info().rss / 2**20, 1)
        except psutil.Error:
            pass
    cfg_d = load_config()
    svc_d = build_service(cfg_d)
    svc_d.dedup.r.flushdb()                       # worker'lar dedup'u her durumda yazar; temiz başla
    rep = [f for _, f in paced_p[:100]]
    first = [svc_d.predict_and_explain(f) for f in rep]
    wait_final(svc_d, [b["request_id"] for b in first if b["explanation"]["stage"] == "pending"], timeout=30)
    again = [svc_d.predict_and_explain(f) for f in rep]
    dedup = {"n_repeat": len(rep),
             "first_pending": sum(b["explanation"]["stage"] == "pending" for b in first),
             "repeat_final_from_dedup": sum(bool(b["explanation"].get("dedup")) for b in again),
             "repeat_wall_ms_p50_dedup": pct([b["timings_ms"]["total"] for b in again if b["explanation"].get("dedup")])}

    def path_stats(df):
        return {s: pct(df[df.stage == s].wall_ms) for s in ("preliminary", "pending", "final") if (df.stage == s).any()}

    report = {
        "n_workers": len(workers), "worker_pool": config.celery.worker_pool,
        "paced": {"responses_ms": path_stats(df_paced),
                  "stage_breakdown_ms_pending": {c: pct(df_paced[df_paced.stage == "pending"][c])
                                                 for c in df_paced.columns if c.startswith("t_")},
                  "stage_breakdown_ms_preliminary": {c: pct(df_paced[df_paced.stage == "preliminary"][c].dropna())
                                                     for c in df_paced.columns if c.startswith("t_")},
                  **comp_paced},
        "burst": {"n": len(burst_p), "send_seconds": round(t_send, 3),
                  "send_rate_per_s": round(len(burst_p) / t_send, 1),
                  "pending_rate_per_s": round(comp_burst["n_pending"] / t_send, 1),
                  "drain_seconds": None if t_drain is None else round(t_drain, 3),
                  "max_sampled_queue_depth": int(max(depth)), "responses_ms": path_stats(df_burst), **comp_burst},
        "sync_same_burst": {"responses_ms": path_stats(df_sync)},
        "parity": parity,
        "message": {"msgpack_bytes": len(packb(msg)), "json_bytes": len(as_json.encode())},
        "memory": {"worker_rss_mb": rss, "broker_used_mb_after": round(used1 / 2**20, 2),
                   "broker_bytes_per_record_est": round((used1 - used0) / n_records, 1)},
        "dedup": dedup,
    }
    tag = tag or f"{len(workers)}w"
    out = config.path("artifacts_dir") / "reports" / f"step15_async_report_{tag}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    log.info("yazıldı: %s", out)
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    import sys
    print(json.dumps(main(tag=sys.argv[1] if len(sys.argv) > 1 else None), indent=2, ensure_ascii=False))
