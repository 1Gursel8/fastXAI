"""Adım 16 — İki aşamalı açıklama modeli: örnekleme, doğrulama kaydı, sevkiyat, toplu doğrulama, bildirim.

Redis testleri kendi geçici redis-server süreçlerini açar (tests/test_async.py yardımcıları);
servis testleri gerçek artifact'lar gerektirir.
"""
import functools
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from app.config import load_config
from app.tasks.serialization import parse_shap_message, shap_message, unpackb
from app.tasks.verification import (dispatch_once, drain, is_sampled, pending_count, pending_keys, read_metrics,
                                    reset_state, sample_u)
from tests.test_async import (CONFIG, REDIS, TempRedis, async_config, needs_artifacts, needs_redis,
                              pop_task_messages, x_vector)


@pytest.fixture(scope="module")
def redis_pair_v(tmp_path_factory):
    if REDIS is None:
        pytest.skip("redis-server yok")
    tmp = tmp_path_factory.mktemp("redis_v")
    broker, cache = TempRedis(tmp, "64mb", "noeviction"), TempRedis(tmp, "64mb", "allkeys-lru")
    yield broker, cache
    broker.stop()
    cache.stop()


@pytest.fixture(scope="module")
def svc(redis_pair_v):
    from app.api.service import ExplainService
    broker, cache = redis_pair_v
    cfg = async_config(broker, cache)
    cfg.redis.dedup_enabled = False
    return ExplainService(cfg)


@pytest.fixture(scope="module")
def sync_svc():
    from app.api.service import build_service
    return build_service(load_config(), explain_mode="sync", result_store="memory")


@pytest.fixture()
def clean(svc, redis_pair_v):
    broker, _ = redis_pair_v
    broker.client.flushdb()
    yield broker
    broker.client.flushdb()


@functools.lru_cache(maxsize=1)
def _payloads():
    import math

    import pandas as pd
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits
    art = CONFIG.path("artifacts_dir")
    raw = load_raw(CONFIG)
    raw = raw[raw["SK_ID_CURR"].isin(load_splits(CONFIG)["test"].iloc[:300])].reset_index(drop=True)
    off = pd.read_csv(art / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    out = []
    for _, r in raw.iterrows():
        f = {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
             for k, v in r.drop(["SK_ID_CURR", "TARGET"]).items()}
        out.append((int(r["SK_ID_CURR"]), f, bool(off.loc[int(r["SK_ID_CURR"]), "is_served"])))
    return out


def all_pending(client) -> list:
    """İki bekleyen doğrulama kümesinin üyeleri (adım 23: öncelikli + normal), zamana göre."""
    rows = [(sc, m) for k in pending_keys(CONFIG) for m, sc in client.zrange(k, 0, -1, withscores=True)]
    return [m for _, m in sorted(rows, key=lambda r: r[0])]


def served_payloads(rows, n):
    return [f for _, f, s in rows if s][:n]


def worker_state(svc):
    from app.tasks.celery_tasks import WorkerState
    return WorkerState(svc.config)


# ------------------------------------------------------------------ örnekleme (Redis gerekmez)
def test_verification_rate_sampling():
    # spec §10: rate=0,5 iken ~yarısı doğrulamaya giriyor; K17: tohumlu ve iç içe örneklem
    cfg = load_config()
    X = [x_vector(i) for i in range(4000)]
    picked = {}
    for rate in (1.0, 0.5, 0.25, 0.1, 0.0):
        cfg.verification.verification_rate = rate
        picked[rate] = {i for i, x in enumerate(X) if is_sampled(x, cfg)}
    assert len(picked[1.0]) == 4000 and len(picked[0.0]) == 0
    assert 0.47 < len(picked[0.5]) / 4000 < 0.53
    assert 0.22 < len(picked[0.25]) / 4000 < 0.28
    assert picked[0.1] <= picked[0.25] <= picked[0.5] <= picked[1.0]      # düşük oran ⊂ yüksek oran
    assert all(sample_u(X[i], 42) == sample_u(X[i].copy(), 42) for i in range(50))   # deterministik
    assert sum(sample_u(X[i], 42) != sample_u(X[i], 7) for i in range(50)) == 50     # tohum etkili


# ------------------------------------------------------------------ servis: doğrulama kaydı
@needs_artifacts
@needs_redis
def test_hit_still_queues_verification(svc, sync_svc, clean):
    # spec §10: hit olsa DA arka plan doğrulaması kuyruğa giriyor (önce bekleyen doğrulamalar kümesine)
    f = served_payloads(_payloads(), 1)[0]
    body = svc.predict_and_explain(f)
    e = body["explanation"]
    assert e["stage"] == "preliminary" and e["verification_status"] == "queued"
    members = all_pending(clean.client)
    assert len(members) == 1
    msg = parse_shap_message(unpackb(members[0]))
    x, xi, _ = sync_svc.transform_row(f)
    res = sync_svc.router.query(body["decision"], xi)
    assert msg["request_id"] == body["request_id"]
    assert msg["x_model"].tobytes() == x[0].tobytes()                      # K6: tam ham vektör
    assert msg["preliminary_shap"].tobytes() == res.shap.astype(np.float32).tobytes()   # gösterilen açıklama
    assert pop_task_messages(clean.client, CONFIG.queues.urgent_name) == []   # acil hatta değil
    assert svc.get_explanation(body["request_id"])["stage"] == "preliminary"


@needs_artifacts
@needs_redis
def test_cache_hit_returns_no_shap_call_with_verification(svc, clean, monkeypatch):
    # K8 (en kritik test) adım 16 hâliyle: doğrulama kaydı yazılırken de istek yolunda TreeSHAP YOK
    def boom(*a, **k):
        raise AssertionError("ön açıklama yolunda TreeSHAP çağrıldı")
    monkeypatch.setattr(svc.engine, "explain", boom)
    for f in served_payloads(_payloads(), 5):
        assert svc.predict_and_explain(f)["explanation"]["stage"] == "preliminary"
    assert pending_count(clean.client, CONFIG) == 5


@needs_artifacts
@needs_redis
def test_not_sampled_is_marked_and_not_queued(svc, clean, monkeypatch):
    monkeypatch.setattr(svc.config.verification, "verification_rate", 0.0)
    body = svc.predict_and_explain(served_payloads(_payloads(), 1)[0])
    assert body["explanation"]["verification_status"] == "not_sampled"
    assert pending_count(clean.client, CONFIG) == 0
    got = svc.get_explanation(body["request_id"])
    assert got["stage"] == "preliminary" and got["verification_status"] == "not_sampled"


@needs_artifacts
@needs_redis
def test_dispatch_once_moves_oldest_batch_to_verify_queue(svc, clean):
    from app.tasks.celery_app import VERIFY_TASK
    bodies = [svc.predict_and_explain(f) for f in served_payloads(_payloads(), 5)]
    # adım 23: sınıra yakınlar (öncelikli küme) önce, her kümede en eski önce
    near = [b["request_id"] for b in bodies if b["explanation"].get("verification_priority") == "near_boundary"]
    rids = near + [b["request_id"] for b in bodies if b["request_id"] not in near]
    assert dispatch_once(clean.client, svc.celery, svc.config, max_items=3) == 3
    assert pending_count(clean.client, CONFIG) == 2
    msgs = pop_task_messages(clean.client, CONFIG.queues.verify_name)
    assert len(msgs) == 1 and msgs[0]["task"] == VERIFY_TASK
    batch = msgs[0]["args"][0]
    assert [m["request_id"] for m in batch] == rids[:3]                    # en eski önce
    assert drain(clean.client, svc.celery, svc.config) == 2
    assert pending_count(clean.client, CONFIG) == 0
    assert dispatch_once(clean.client, svc.celery, svc.config) == 0


# ------------------------------------------------------------------ doğrulama worker'ı
@needs_artifacts
@needs_redis
def test_verification_completes_with_own_explanation_and_discrepancy(svc, sync_svc, clean):
    from app.tasks.celery_tasks import run_verify
    from benchmark.evaluate_metrics import discrepancy
    P = served_payloads(_payloads(), 20)
    bodies = [svc.predict_and_explain(f) for f in P]
    batch = [unpackb(m) for m in all_pending(clean.client)]
    recs = run_verify(batch, worker_state(svc), dispatched_at=time.time())
    assert len(recs) == 20 and all(r["status"] == "done" for r in recs)
    n_changed = 0
    for f, b in zip(P, bodies):
        got = svc.get_explanation(b["request_id"])
        ref = sync_svc.predict_and_explain(f, force_treeshap=True)["explanation"]   # kendi TreeSHAP'ı
        assert got["stage"] == "final" and got["is_verified"] is True and got["verification_status"] == "verified"
        assert [r["feature"] for r in got["top_reasons"]] == [r["feature"] for r in ref["top_reasons"]]
        assert got["preliminary_top_reasons"] == b["explanation"]["top_reasons"]   # gösterilen korunuyor
        x, xi, _ = sync_svc.transform_row(f)
        prelim = sync_svc.router.query(b["decision"], xi).shap[None, :]
        d = discrepancy(prelim, sync_svc.engine.explain(x))
        assert got["discrepancy"]["top1_changed"] == bool(d["top1_changed"][0])
        assert got["was_updated"] == bool(d["top1_changed"][0])               # kullanıcı kararı: ana neden
        assert got["discrepancy"]["cosine"] == pytest.approx(float(d["cosine"][0]), abs=1e-5)
        n_changed += got["was_updated"]
    m = read_metrics(clean.client, svc.config)
    assert m["accept"]["n_verified"] + m["reject"]["n_verified"] == 20
    assert m["accept"]["n_top1_changed"] + m["reject"]["n_top1_changed"] == n_changed
    assert clean.client.xlen(CONFIG.verification.notification_stream) == n_changed


@needs_artifacts
@needs_redis
def test_top1_change_triggers_update(svc, clean):
    # spec §10: kritik tutarsızlıkta güncelleme bildirimi; ana neden aynıysa bildirim yok
    from app.tasks.celery_tasks import run_verify
    from app.tasks.verification import read_notifications
    state = worker_state(svc)
    x, _, _ = svc.transform_row(served_payloads(_payloads(), 1)[0])
    true = state.engine.explain(x)[0]
    j_true = int(np.abs(true).argmax())
    same = true.copy()                                                     # ana neden aynı
    wrong = np.zeros_like(true); wrong[(j_true + 1) % len(true)] = 1.0     # ana neden farklı
    for rid in ("ayni", "farkli"):
        svc.store.put(rid, {"decision": "ACCEPTED", "created_at": time.time(),
                            "explanation": {"stage": "preliminary", "source": "cache", "is_verified": False,
                                            "verification_status": "queued", "top_reasons": []}})
    batch = [shap_message("ayni", x[0], svc.model_version, "accept", time.time(), preliminary_shap=same),
             shap_message("farkli", x[0], svc.model_version, "accept", time.time(), preliminary_shap=wrong)]
    run_verify(batch, state)
    a, b = svc.get_explanation("ayni"), svc.get_explanation("farkli")
    assert a["was_updated"] is False and a["discrepancy"]["top1_changed"] is False
    assert b["was_updated"] is True and b["discrepancy"]["top1_changed"] is True
    ev = read_notifications(clean.client, svc.config)
    assert len(ev) == 1 and ev[0]["request_id"] == "farkli"
    assert ev[0]["final_top1"] == svc.feature_names[j_true]
    assert read_metrics(clean.client, svc.config)["accept"]["n_top1_changed"] == 1


@needs_artifacts
@needs_redis
def test_verify_model_version_mismatch_marked_failed(svc, clean):
    from app.tasks.celery_tasks import run_verify
    svc.store.put("eski", {"decision": "REJECTED", "created_at": time.time(),
                           "explanation": {"stage": "preliminary", "source": "cache", "is_verified": False,
                                           "verification_status": "queued", "top_reasons": []}})
    run_verify([shap_message("eski", x_vector(), "eskimodel", "reject", time.time(), preliminary_shap=x_vector(1))],
               worker_state(svc))
    got = svc.get_explanation("eski")
    assert got["verification_status"] == "failed" and got["stage"] == "preliminary"
    assert read_metrics(clean.client, svc.config)["reject"]["n_failed"] == 1


@needs_artifacts
@needs_redis
def test_health_reports_live_verification(svc, clean):
    from app.tasks.celery_tasks import run_verify
    for f in served_payloads(_payloads(), 4):
        svc.predict_and_explain(f)
    run_verify([unpackb(m) for m in all_pending(clean.client)],
               worker_state(svc))
    clean.client.delete(*pending_keys(CONFIG))
    h = svc.health()["verification"]
    assert h["pending"] == 0 and h["live"]["accept"]["n_verified"] + h["live"]["reject"]["n_verified"] == 4


@needs_artifacts
@needs_redis
def test_real_verify_worker_end_to_end(svc, redis_pair_v):
    # Bitti kriteri: ön açıklama → bekleyen doğrulama → sevkiyat → GERÇEK doğrulama worker'ı → final
    broker, cache = redis_pair_v
    broker.client.flushdb()
    env = {**os.environ, "FASTXAI_BROKER_URL": broker.url, "FASTXAI_CACHE_URL": cache.url}
    celery = Path(sys.executable).with_name("celery")
    w = subprocess.Popen([str(celery), "-A", "app.tasks.celery_app", "worker", "-Q", CONFIG.queues.verify_name,
                          "-P", "solo", "-n", "testverify@%h", "--without-gossip", "--without-mingle",
                          "--loglevel=WARNING"], cwd=Path(__file__).resolve().parents[1], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        rids = [svc.predict_and_explain(f)["request_id"] for f in served_payloads(_payloads(), 10)]
        assert drain(broker.client, svc.celery, svc.config) == 10
        deadline = time.time() + 60
        while time.time() < deadline:
            got = [svc.get_explanation(r) for r in rids]
            if all(g["verification_status"] == "verified" for g in got):
                break
            time.sleep(0.2)
        assert all(g["stage"] == "final" and g["is_verified"] and g["discrepancy"] is not None for g in got)
    finally:
        w.terminate()
        w.wait(timeout=20)
        broker.client.flushdb()
