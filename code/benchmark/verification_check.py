"""Adım 16 — İki aşamalı modelin uçtan uca ölçümü (gerçek Redis + gerçek worker'lar).

Önce:  python -m app.tasks.redis_local start  ve  python -m app.tasks.workers_local start   (4 acil + 1 doğrulama)
Çalıştırma: .venv/bin/python -m benchmark.verification_check

Ölçülenler:
  1. Canlı doğrulama ↔ adım 13 çevrimdışı ölçüm, AYNI başvurularda satır satır: kritik tutarsızlık aynı mı?
  2. Ağaç ve karar sınırı bandı kırılımıyla canlı kritik tutarsızlık; bildirim sayısı = ana nedeni değişen sayısı
  3. Toplu doğrulamanın maliyeti: başvuru başına TreeSHAP (toplu) ↔ acil hattaki tekil TreeSHAP
  4. Doğrulama kaydının ön açıklama yanıtına ek maliyeti (oran 1,0 ↔ 0,0; worker'lar boşta, arka arkaya)
  5. Örnekleme: oran < 1 iken seçilen alt kümeden tahmin edilen tutarsızlık ↔ gerçek oran (yansızlık, K17).
     Örnekleme kararı başvurunun içeriğinin saf bir fonksiyonu olduğundan, oran r'nin seçeceği başvurular
     oran 1,0 koşumundan birebir çıkarılabilir (tests/test_verification.py bu eşitliği doğruluyor).
Doğrulama sevkiyatı ADIM 16'da elle (drain) yapılır; periyodik sevkiyat adım 17'de. Bu yüzden "doğrulama
gecikmesi" burada sevkiyatın ne zaman yapıldığına bağlıdır ve sistemin bir özelliği olarak yorumlanmaz.

Çıktılar (kullanıcı kararı: bütün rapor çıktıları results/ altında):
  results/step16_iki_asamali_model/data/   step16_verification.csv (her doğrulama), step16_response_times.csv,
                                            step16_treeshap_costs.csv, step16_verification.json (özet + koşullar)
  results/step16_iki_asamali_model/{figures,tables}/   benchmark.generate_reports step16 (bu betik sonunda çağırır)
"""
import json
import logging
import platform
import subprocess
import time

import numpy as np
import pandas as pd

from app.config import load_config

log = logging.getLogger(__name__)
STEP_SLUG = "step16_iki_asamali_model"


def pct(v) -> dict:
    a = np.asarray(v, dtype=float)
    if len(a) == 0:
        return {"n": 0}
    p50, p95, p99 = np.percentile(a, [50, 95, 99])
    return {"n": int(len(a)), "p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3),
            "mean": round(float(a.mean()), 3)}


def wait_verified(svc, rids, timeout: float) -> dict:
    pending, done = set(rids), {}
    deadline = time.time() + timeout
    while pending and time.time() < deadline:
        for r in list(pending):
            rec = svc.store.get(r)
            if rec and rec.get("verification") is not None:
                done[r] = rec
                pending.discard(r)
        if pending:
            time.sleep(0.05)
    return done


def wait_final(svc, rids, timeout: float) -> None:
    pending = set(rids)
    deadline = time.time() + timeout
    while pending and time.time() < deadline:
        pending = {r for r in pending if (svc.store.get(r) or {}).get("final") is None}
        time.sleep(0.05)


def served_overhead(svc, payloads, n: int = 300) -> dict:
    """Ön açıklama yanıtı: doğrulama kaydı yazılırken (oran 1,0) ↔ yazılmazken (oran 0,0)."""
    from app.tasks.verification import reset_state
    out, raw = {}, []
    original = svc.config.verification.verification_rate
    for rate in (0.0, 1.0, 0.0, 1.0):                             # sıralı iki tekrar (ısınma etkisini dengeler)
        svc.config.verification.verification_rate = rate
        ts = []
        for f in payloads[:n]:
            t = time.perf_counter()
            svc.predict_and_explain(f)
            ts.append((time.perf_counter() - t) * 1e3)
        out.setdefault(str(rate), []).extend(ts)
        raw += [{"verification_rate": rate, "response_ms": v} for v in ts]
    svc.config.verification.verification_rate = original
    reset_state(svc.store.r, svc.config)
    return {k: pct(v) for k, v in out.items()}, raw


def notification_write_cost(broker, reps: int = 2000) -> dict:
    """Kullanıcı sorusu (adım 16): bildirim akışı (XADD) broker'ı yavaşlatır mı? Doğrulama sonucunun
    yazılması tek başına ↔ aynı pipeline + XADD ↔ XADD ayrı gidiş-dönüş; sunucu µs/komut; olay başına bellek."""
    import os
    key, stream = "bench:verification", "bench:notifications"
    blob = os.urandom(2000)
    ev = {"request_id": "x" * 36, "tree_kind": "accept", "preliminary_top1": "EXT_SOURCE_3",
          "final_top1": "EXT_SOURCE_2", "ts": "1.0"}

    def only_record():
        p = broker.pipeline(); p.hset(key, "verification", blob); p.expire(key, 100); p.execute()

    def with_xadd():
        p = broker.pipeline(); p.hset(key, "verification", blob); p.expire(key, 100)
        p.xadd(stream, ev, maxlen=100000, approximate=True); p.execute()

    def xadd_alone():
        broker.xadd(stream, ev, maxlen=100000, approximate=True)

    broker.config_resetstat()
    out = {}
    for name, fn in (("kayıt (HSET+EXPIRE)", only_record), ("kayıt + bildirim, aynı pipeline", with_xadd),
                     ("bildirim ayrı gidiş-dönüş", xadd_alone)):
        for _ in range(50):
            fn()
        ts = []
        for _ in range(reps):
            t = time.perf_counter()
            fn()
            ts.append((time.perf_counter() - t) * 1e3)
        out[name] = pct(ts)
    st = broker.info("commandstats")
    server = {c: round(st[f"cmdstat_{c}"]["usec_per_call"], 3) for c in ("xadd", "hset", "expire")}
    n_ev = int(broker.xlen(stream))
    mem = int(broker.memory_usage(stream) or 0)
    broker.delete(key, stream)
    return {"client_ms": out, "server_usec_per_call": server, "events": n_ev,
            "bytes_per_event": round(mem / max(n_ev, 1), 1)}


def main(n: int = 3000) -> dict:
    from app.api.service import build_service
    from app.tasks import redis_local, workers_local
    from app.tasks.verification import drain, read_metrics, read_notifications, reset_state, sample_u
    from benchmark.async_check import payloads_from_test

    config = load_config()
    if not all(v["running"] for v in redis_local.status(config).values()):
        raise SystemExit("Redis çalışmıyor: python -m app.tasks.redis_local start")
    alive = [w["name"] for w in workers_local.status(config) if w["alive"]]
    if not any(a.startswith("verify") for a in alive) or not any(a.startswith("urgent") for a in alive):
        raise SystemExit("acil ve doğrulama worker'ları gerekli: python -m app.tasks.workers_local start")
    config.redis.dedup_enabled = False
    svc = build_service(config)
    broker = svc.store.r
    reset_state(broker, config)
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    P = payloads_from_test(config, n)
    served_P = [f for sid, f in P if offline.loc[sid, "is_served"]]

    # 4) ek maliyet — önce, worker'lar boştayken
    overhead, overhead_raw = served_overhead(svc, served_P)
    xadd_cost = notification_write_cost(broker)

    # 1–2) bütün istekler, oran 1,0
    reset_state(broker, config)
    t0 = time.time()
    rows = []
    for sid, f in P:
        b = svc.predict_and_explain(f)
        rows.append({"SK_ID_CURR": sid, "request_id": b["request_id"], "stage": b["explanation"]["stage"],
                     "tree_kind": b["explanation"]["tree_kind"],
                     "verification_status": b["explanation"]["verification_status"], "x": None})
    t_send = time.time() - t0
    df = pd.DataFrame(rows).set_index("SK_ID_CURR")
    wait_final(svc, df[df.stage == "pending"].request_id.tolist(), timeout=120)
    n_pending_verify = int(broker.zcard(config.verification.pending_key))
    t_dispatch = time.time()
    n_dispatched = drain(broker, svc.celery, config)
    served_rids = df[df.stage == "preliminary"].request_id.tolist()
    done = wait_verified(svc, served_rids, timeout=300)
    t_done = time.time()

    recs = []
    for sid, r in df[df.stage == "preliminary"].iterrows():
        v = done.get(r.request_id, {}).get("verification")
        if v is None or v.get("status") != "done":
            continue
        o = offline.loc[sid]
        f = dict(P)[sid]
        x, _, _ = svc.transform_row(f)
        recs.append({"SK_ID_CURR": sid, "tree_kind": r.tree_kind, "near_boundary": bool(o.near_boundary),
                     "top1_changed": v["discrepancy"]["top1_changed"],
                     "topk_set_changed": v["discrepancy"]["topk_set_changed"],
                     "topk_order_changed": v["discrepancy"]["topk_order_changed"],
                     "cosine": v["discrepancy"]["cosine"], "kendall_tau": v["discrepancy"]["kendall_tau"],
                     "rmse": v["discrepancy"]["rmse"], "was_updated": v["was_updated"],
                     "preliminary_top1": v["preliminary_top1"], "final_top1": v["final_top1"],
                     "batch_started_at": v["started_at"],
                     "offline_top1_changed": not bool(o.top1_match), "offline_cosine": float(o.cosine),
                     "batch_size": v["batch_size"], "treeshap_per_item_ms": v["timings_ms"]["treeshap_per_item"],
                     "processing_after_dispatch_ms": (v["completed_at"] - v["dispatched_at"]) * 1e3,
                     "sample_u": sample_u(x[0], config.verification.verification_seed)})
    R = pd.DataFrame(recs)
    from benchmark.report_style import step_dirs
    data_dir = step_dirs(STEP_SLUG)["data"]
    out_csv = data_dir / "step16_verification.csv"
    R.to_csv(out_csv, index=False)
    pd.DataFrame(overhead_raw).to_csv(data_dir / "step16_response_times.csv", index=False)

    # acil hattın tekil TreeSHAP'ı (karşılaştırma için)
    urgent_ts = []
    for rid in df[df.stage == "pending"].request_id:
        fin = (svc.store.get(rid) or {}).get("final")
        if fin and fin.get("status") == "done":
            urgent_ts.append(fin["timings_ms"]["treeshap"])
    per_batch = R.groupby("batch_started_at").agg(per_item=("treeshap_per_item_ms", "first"),
                                                  size=("batch_size", "first")).reset_index()
    pd.DataFrame([{"kind": "acil hat (tekil)", "ms_per_item": v, "batch_size": 1} for v in urgent_ts]
                 + [{"kind": "doğrulama (toplu)", "ms_per_item": r.per_item, "batch_size": int(r.size)}
                    for r in per_batch.itertuples()]).to_csv(data_dir / "step16_treeshap_costs.csv", index=False)

    def rate_table(sub):
        return {"n": int(len(sub)), "critical_discrepancy": round(float(sub.top1_changed.mean()), 4),
                "offline_critical_discrepancy": round(float(sub.offline_top1_changed.mean()), 4),
                "topk_set_changed": round(float(sub.topk_set_changed.mean()), 4),
                "topk_order_changed": round(float(sub.topk_order_changed.mean()), 4),
                "mean_cosine": round(float(sub.cosine.mean()), 4)}

    # 5) örnekleme ve yansız tahmin
    true_rate = float(R.top1_changed.mean())
    sampling = {}
    for rate in (1.0, 0.5, 0.25, 0.1):
        sub = R[R.sample_u < rate]
        p = float(sub.top1_changed.mean())
        se = (p * (1 - p) / len(sub)) ** 0.5
        sampling[str(rate)] = {"n_verified": int(len(sub)), "share": round(len(sub) / len(R), 4),
                               "estimated_critical": round(p, 4), "ci95": [round(p - 1.96 * se, 4), round(p + 1.96 * se, 4)],
                               "true_critical": round(true_rate, 4),
                               "unverified_wrong_top1_share_of_served": round(float(R[R.sample_u >= rate].top1_changed.sum()) / len(R), 4)}
    live = read_metrics(broker, config)
    notifications = int(broker.xlen(config.verification.notification_stream))
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "code"], capture_output=True,
                                    text=True).stdout.strip())
    except Exception:
        commit, dirty = None, None

    report = {
        "conditions": {"machine": f"{platform.machine()} / {platform.system()} (Apple M1, 8 GB)",
                       "workers": alive, "n_requests": n, "verification_rate": config.verification.verification_rate,
                       "verify_batch_size": config.queues.verify_batch_size, "dedup": False,
                       "model_version": svc.model_version, "git_commit": commit,
                       "git_uncommitted_changes": dirty,
                       "dispatch": "elle (drain), bütün istekler gönderildikten sonra — adım 16"},
        "counts": {"requests": n, "served": int((df.stage == "preliminary").sum()),
                   "pending_verifications_written": n_pending_verify, "dispatched": n_dispatched,
                   "verified": int(len(R)), "send_seconds": round(t_send, 2),
                   "verify_seconds_after_dispatch": round(t_done - t_dispatch, 2)},
        "parity_with_step13": {
            "top1_changed_agreement": round(float((R.top1_changed == R.offline_top1_changed).mean()), 6),
            "n_disagree": int((R.top1_changed != R.offline_top1_changed).sum()),
            "cosine_max_abs_diff": round(float((R.cosine - R.offline_cosine).abs().max()), 6)},
        "live_discrepancy": {"all": rate_table(R), "accept": rate_table(R[R.tree_kind == "accept"]),
                             "reject": rate_table(R[R.tree_kind == "reject"]),
                             "near_boundary": rate_table(R[R.near_boundary]), "far": rate_table(R[~R.near_boundary])},
        "live_counters": live,
        "notifications": {"stream_events": notifications, "top1_changed": int(R.top1_changed.sum()),
                          "was_updated": int(R.was_updated.sum()), "latest": read_notifications(broker, config, 3)},
        "cost": {"verify_treeshap_per_item_ms": pct(per_batch.per_item) if len(R) else None,
                 "verify_batch_sizes": sorted(R.batch_size.unique().tolist()),
                 "urgent_single_treeshap_ms": pct(urgent_ts),
                 "batch_speedup_vs_single_p50": round(pct(urgent_ts)["p50"] / float(R.treeshap_per_item_ms.median()), 3)
                 if len(R) and urgent_ts else None,
                 "processing_after_dispatch_ms": pct(R.processing_after_dispatch_ms)},
        "served_response_overhead_ms": overhead,
        "notification_write_cost": xadd_cost,
        "sampling": sampling,
    }
    out_json = data_dir / "step16_verification.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    log.info("yazıldı: %s", data_dir)
    from benchmark.generate_reports import step16
    step16()
    return report


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    rep = main()
    print(json.dumps({k: rep[k] for k in ("counts", "parity_with_step13", "live_discrepancy", "notifications",
                                          "cost", "served_response_overhead_ms", "sampling")},
                     indent=1, ensure_ascii=False, default=str))
