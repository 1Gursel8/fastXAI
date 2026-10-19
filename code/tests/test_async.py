"""Adım 15 — Celery + iki Redis + msgpack: serileştirme, sonuç deposu, dedup, acil kuyruk.

Redis testleri kendi geçici redis-server süreçlerini rastgele portlarda açar (geliştirme Redis'ine
dokunmaz); redis-server yoksa atlanır. Servis testleri gerçek artifact'lar gerektirir.
"""
import base64
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from app.config import load_config
from app.tasks.serialization import packb, parse_shap_message, shap_message, unpackb

REDIS = shutil.which("redis-server")
needs_redis = pytest.mark.skipif(REDIS is None, reason="redis-server yok")
CONFIG = load_config()
ART = CONFIG.path("artifacts_dir")
needs_artifacts = pytest.mark.skipif(
    not ((ART / "index" / "index_meta.json").exists() and (ART / "reports" / "results_offline_test.csv").exists()),
    reason="Gerçek artifact'lar yok (adım 1–13 çalıştırılmalı)")


# ------------------------------------------------------------------ yardımcılar
def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TempRedis:
    def __init__(self, tmp: Path, maxmemory: str, policy: str):
        import redis
        self.port = free_port()
        self.dir = tmp / f"redis{self.port}"
        self.dir.mkdir()
        self.proc = subprocess.Popen([REDIS, "--port", str(self.port), "--bind", "127.0.0.1", "--save", "",
                                      "--appendonly", "no", "--maxmemory", maxmemory,
                                      "--maxmemory-policy", policy, "--dir", str(self.dir)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.url = f"redis://127.0.0.1:{self.port}/0"
        self.client = redis.Redis.from_url(self.url)
        for _ in range(100):
            try:
                if self.client.ping():
                    return
            except Exception:
                time.sleep(0.05)
        raise RuntimeError("geçici redis başlamadı")

    def stop(self):
        self.proc.terminate()
        self.proc.wait(timeout=10)


@pytest.fixture(scope="module")
def redis_pair(tmp_path_factory):
    if REDIS is None:
        pytest.skip("redis-server yok")
    tmp = tmp_path_factory.mktemp("redis")
    broker = TempRedis(tmp, "64mb", "noeviction")
    cache = TempRedis(tmp, "64mb", "allkeys-lru")
    yield broker, cache
    broker.stop()
    cache.stop()


def async_config(broker, cache, **redis_overrides):
    cfg = load_config()
    cfg.redis.broker_url, cfg.redis.cache_url = broker.url, cache.url
    cfg.api.explain_mode, cfg.api.result_store = "async", "redis"
    for k, v in redis_overrides.items():
        setattr(cfg.redis, k, v)
    return cfg


def pop_task_messages(client, queue: str) -> list[dict]:
    """Kuyruktaki Celery mesajlarını (kombu Redis zarfı → msgpack gövde) çözer ve kuyruktan alır."""
    out = []
    while True:
        raw = client.rpop(queue)
        if raw is None:
            return out
        env = json.loads(raw)
        assert env["content-type"] == "application/x-msgpack"          # JSON'a düşülmedi (spec §9)
        body = base64.b64decode(env["body"]) if env["properties"].get("body_encoding") == "base64" else env["body"]
        args, kwargs, _embed = unpackb(body)
        out.append({"task": env["headers"]["task"], "args": args})


def x_vector(seed=0, n=249):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n).astype(np.float32)
    x[[3, 17, 100]] = np.nan
    x[5] = -0.0
    return x


# ------------------------------------------------------------------ msgpack
def test_msgpack_roundtrip():
    # spec §10: serileştirme veri kaybetmiyor — NaN, −0,0 ve float32 bit düzeyinde (K6)
    from kombu.serialization import dumps, loads, prepare_accept_content
    x, pre = x_vector(1), x_vector(2)
    for prelim in (None, pre):
        msg = shap_message("rid-1", x, "5b67348379f3", "reject", enqueued_at=1234.5, preliminary_shap=prelim)
        ctype, enc, payload = dumps([msg], serializer="msgpack")     # Celery'nin kullandığı yol
        assert ctype == "application/x-msgpack"
        back = parse_shap_message(loads(payload, ctype, enc, accept=prepare_accept_content(["msgpack"]))[0])
        assert back["x_model"].dtype == np.float32
        assert back["x_model"].tobytes() == x.tobytes()                # bit düzeyinde (NaN dahil)
        assert np.signbit(back["x_model"][5])
        assert back["request_id"] == "rid-1" and back["tree_kind"] == "reject"
        assert back["model_version"] == "5b67348379f3" and back["enqueued_at"] == 1234.5
        if prelim is None:
            assert back["preliminary_shap"] is None
        else:
            assert back["preliminary_shap"].tobytes() == pre.tobytes()
    assert len(packb(msg)) < 2 * 249 * 4 + 200                          # float listesi değil, ham bayt


def test_message_rejects_bad_fields():
    with pytest.raises(ValueError):
        shap_message("r", x_vector(), "v", "maybe", enqueued_at=0.0)
    with pytest.raises(ValueError):
        parse_shap_message({"request_id": "r"})


def test_celery_uses_msgpack_for_all_three_and_urgent_route():
    # spec §4/§9: üç ayar birden; biri eksik kalırsa sessizce JSON'a düşülür
    from app.tasks.celery_app import URGENT_TASK, make_celery
    app = make_celery(CONFIG)
    assert app.conf.task_serializer == "msgpack" and app.conf.result_serializer == "msgpack"
    assert list(app.conf.accept_content) == ["msgpack"]
    assert app.conf.task_routes[URGENT_TASK]["queue"] == CONFIG.queues.urgent_name
    assert app.conf.task_ignore_result is True


# ------------------------------------------------------------------ sonuç deposu ve dedup
@needs_redis
def test_redis_result_store_roundtrip_ttl_and_final(redis_pair):
    from app.tasks.result_store import RedisResultStore
    broker, cache = redis_pair
    st = RedisResultStore(broker.client, "t:result:", ttl_seconds=172800)
    st.put("a", {"decision": "REJECTED", "shap": None})
    assert 172790 < st.ttl_seconds("a") <= 172800                     # 48 saat
    got = st.get("a")
    assert got["request"]["decision"] == "REJECTED" and got["final"] is None
    st.set_final("a", {"status": "done", "shap": x_vector().tobytes()})
    got = st.get("a")
    assert got["request"]["decision"] == "REJECTED"                   # worker API kaydını ezmiyor
    assert got["final"]["shap"] == x_vector().tobytes()
    assert st.get("yok") is None


@needs_redis
def test_dedup_key_and_graceful_when_cache_down(redis_pair):
    import redis
    from app.tasks.result_store import DedupCache
    broker, cache = redis_pair
    d = DedupCache(cache.client, "t:dedup:", ttl_seconds=300)
    x = x_vector(3)
    k = d.key(x, "v1")
    assert k == d.key(x.copy(), "v1") and k != d.key(x, "v2")         # model sürümü anahtara dahil
    y = x.copy(); y[0] += np.float32(1e-6)
    assert d.key(y, "v1") != k
    d.set(k, {"shap": b"abc"})
    assert d.get(k) == {"shap": b"abc"} and 290 < cache.client.ttl(k) <= 300
    down = DedupCache(redis.Redis(port=free_port(), socket_connect_timeout=0.2), "t:", 300)
    assert down.get(k) is None                                         # erişilemeyen cache = yok sayılır
    down.set(k, {"x": 1})                                              # hata yükseltmez


@needs_redis
def test_broker_noeviction_survives_pressure(tmp_path):
    # spec §10: broker dolduğunda kayıt sessizce silinmiyor, yazma HATA veriyor
    import redis
    from app.tasks.result_store import RedisResultStore
    b = TempRedis(tmp_path, "3mb", "noeviction")
    try:
        st = RedisResultStore(b.client, "p:", ttl_seconds=3600)
        blob = {"shap": os.urandom(20000)}
        written = 0
        with pytest.raises(redis.exceptions.ResponseError, match="maxmemory|OOM"):
            for i in range(10000):
                st.put(f"k{i}", blob)
                written += 1
        assert written > 10
        assert all(st.get(f"k{i}") is not None for i in range(written))   # hiçbiri tahliye edilmedi
    finally:
        b.stop()


@needs_redis
def test_cache_lru_evicts_safely(tmp_path):
    # spec §10: cache dolduğunda eski kayıt silinir, sistem çökmez
    from app.tasks.result_store import DedupCache
    c = TempRedis(tmp_path, "3mb", "allkeys-lru")
    try:
        d = DedupCache(c.client, "l:", ttl_seconds=300)
        keys = [f"l:{i}" for i in range(1000)]
        for k in keys:
            d.set(k, {"shap": os.urandom(20000)})                         # ~20 MB > 3 MB, hata yok
        assert c.client.dbsize() < len(keys)
        assert d.get(keys[-1]) is not None
    finally:
        c.stop()


# ------------------------------------------------------------------ servis (async mod)
@pytest.fixture(scope="module")
def payloads():
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits
    import pandas as pd
    raw = load_raw(CONFIG)
    raw = raw[raw["SK_ID_CURR"].isin(load_splits(CONFIG)["test"].iloc[:300])].reset_index(drop=True)
    offline = pd.read_csv(ART / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    out = []
    for _, row in raw.iterrows():
        f = {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
             for k, v in row.drop(["SK_ID_CURR", "TARGET"]).items()}
        out.append((int(row["SK_ID_CURR"]), f, bool(offline.loc[int(row["SK_ID_CURR"]), "is_served"])))
    return out


@pytest.fixture(scope="module")
def async_service(redis_pair):
    from app.api.service import ExplainService
    broker, cache = redis_pair
    return ExplainService(async_config(broker, cache))


@pytest.fixture(scope="module")
def sync_service():
    from app.api.service import build_service
    return build_service(load_config(), explain_mode="sync", result_store="memory")


@needs_artifacts
@needs_redis
def test_not_served_returns_pending_and_enqueues_full_x_model(async_service, sync_service, payloads, redis_pair):
    from app.tasks.celery_app import URGENT_TASK
    from app.tasks.celery_tasks import WorkerState, run_compute
    broker, cache = redis_pair
    q = CONFIG.queues.urgent_name
    pop_task_messages(broker.client, q)
    sid, feats, _ = next(p for p in payloads if not p[2])
    body = async_service.predict_and_explain(feats)
    e = body["explanation"]
    assert e["stage"] == "pending" and e["is_verified"] is False and e["top_reasons"] is None
    assert e["served_reason"] in ("miss", "gated_by_margin") and "treeshap" not in body["timings_ms"]
    msgs = pop_task_messages(broker.client, q)
    assert len(msgs) == 1 and msgs[0]["task"] == URGENT_TASK              # ACİL kuyrukta
    msg = parse_shap_message(msgs[0]["args"][0])
    x_expected, _, _ = sync_service.transform_row(feats)
    assert msg["x_model"].tobytes() == x_expected[0].tobytes()            # K6: tam ham x_model
    assert msg["request_id"] == body["request_id"] and msg["model_version"] == async_service.model_version
    # GET: worker bitmeden pending
    assert async_service.get_explanation(body["request_id"])["stage"] == "pending"
    # worker gövdesi (Celery'siz) → final; senkron TreeSHAP ile birebir aynı
    state = WorkerState(async_service.config)
    run_compute(msgs[0]["args"][0], state)
    got = async_service.get_explanation(body["request_id"])
    ref = sync_service.predict_and_explain(feats)["explanation"]
    assert got["stage"] == "final" and got["is_verified"] is True
    assert got["top_reasons"] == ref["top_reasons"]
    stored = async_service.store.get(body["request_id"])["final"]["shap"]
    assert stored == sync_service.engine.explain(x_expected)[0].tobytes()  # bit düzeyinde
    assert got["timings_ms"]["queue_wait"] >= 0


@needs_artifacts
@needs_redis
def test_served_path_not_enqueued_and_no_treeshap(async_service, payloads, redis_pair, monkeypatch):
    # adım 15: served yol kuyruğa bir şey atmaz (doğrulama kaydı adım 16'da) ve TreeSHAP çağırmaz (K8)
    broker, _ = redis_pair
    q = CONFIG.queues.urgent_name
    pop_task_messages(broker.client, q)

    def boom(*a, **k):
        raise AssertionError("served yolunda TreeSHAP çağrıldı")
    monkeypatch.setattr(async_service.engine, "explain", boom)
    sid, feats, _ = next(p for p in payloads if p[2])
    body = async_service.predict_and_explain(feats)
    assert body["explanation"]["stage"] == "preliminary" and body["explanation"]["source"] == "cache"
    assert pop_task_messages(broker.client, q) == []
    assert async_service.get_explanation(body["request_id"])["stage"] == "preliminary"


@needs_artifacts
@needs_redis
def test_dedup_returns_final_without_enqueue(async_service, payloads, redis_pair):
    from app.tasks.celery_tasks import WorkerState, run_compute
    broker, _ = redis_pair
    q = CONFIG.queues.urgent_name
    pop_task_messages(broker.client, q)
    sid, feats, _ = [p for p in payloads if not p[2]][1]
    first = async_service.predict_and_explain(feats)
    run_compute(pop_task_messages(broker.client, q)[0]["args"][0], WorkerState(async_service.config))
    again = async_service.predict_and_explain(feats)
    e = again["explanation"]
    assert e["stage"] == "final" and e.get("dedup") is True and e["is_verified"] is True
    assert e["top_reasons"] == async_service.get_explanation(first["request_id"])["top_reasons"]
    assert pop_task_messages(broker.client, q) == []                  # yeniden hesaplanmadı


@needs_artifacts
@needs_redis
def test_model_version_mismatch_not_computed(async_service, redis_pair):
    from app.tasks.celery_tasks import WorkerState, run_compute
    state = WorkerState(async_service.config)
    async_service.store.put("eski", {"explanation": {"stage": "pending", "source": "computed",
                                                     "is_verified": False, "top_reasons": None},
                                     "decision": "ACCEPTED", "created_at": time.time()})
    final = run_compute(shap_message("eski", x_vector(), "eskimodel", "accept", time.time()), state)
    assert final["status"] == "failed" and "uyuşmazlığı" in final["error"]
    assert async_service.get_explanation("eski")["stage"] == "failed"


@needs_artifacts
@needs_redis
def test_backend_down_returns_503(payloads, redis_pair):
    from fastapi.testclient import TestClient
    from app.api.main import create_app
    from app.api.service import ExplainService
    broker, cache = redis_pair
    cfg = async_config(broker, cache)
    cfg.redis.broker_url = f"redis://127.0.0.1:{free_port()}/0"          # kimse dinlemiyor
    cfg.redis.socket_timeout_seconds = 0.2
    with TestClient(create_app(lambda: ExplainService(cfg))) as client:
        sid, feats, _ = next(p for p in payloads if not p[2])
        r = client.post("/predict-and-explain", json={"features": feats})
        assert r.status_code == 503
        h = client.get("/health").json()
        assert h["broker"]["ok"] is False
        assert h["warm_up"]["broker"] is False                         # ısıtma başarısız ama servis açıldı


@needs_artifacts
@needs_redis
def test_real_worker_completes_pending_request(async_service, payloads, redis_pair):
    # Bitti kriteri: miss → acil kuyruk → gerçek Celery worker'ı → sonuç geri geliyor
    broker, cache = redis_pair
    pop_task_messages(broker.client, CONFIG.queues.urgent_name)
    cache.client.flushall()                                           # önceki testlerin dedup kayıtları
    env = {**os.environ, "FASTXAI_BROKER_URL": broker.url, "FASTXAI_CACHE_URL": cache.url}
    celery = Path(sys.executable).with_name("celery")
    w = subprocess.Popen([str(celery), "-A", "app.tasks.celery_app", "worker", "-Q", CONFIG.queues.urgent_name,
                          "-P", "solo", "-n", "testworker@%h", "--without-gossip", "--without-mingle",
                          "--loglevel=WARNING"], cwd=Path(__file__).resolve().parents[1], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        rids = [async_service.predict_and_explain(f)["request_id"] for _, f, served in payloads[:60] if not served][:10]
        deadline = time.time() + 60
        while time.time() < deadline:
            got = [async_service.get_explanation(r) for r in rids]
            if all(g["stage"] == "final" for g in got):
                break
            time.sleep(0.2)
        assert all(g["stage"] == "final" and g["top_reasons"] for g in got)
    finally:
        w.terminate()
        w.wait(timeout=20)


@needs_artifacts
@needs_redis
def test_warm_up_connects_and_declares_queue(async_service, redis_pair):
    # Adım 15 eki: bağlantılar açılışta kuruluyor; mesaj GÖNDERİLMİYOR
    broker, _ = redis_pair
    rep = async_service.warm_up_report
    assert rep["broker"] and rep["queue_declared"] and rep["celery_backend"] and rep["cache"] is True
    pop_task_messages(broker.client, CONFIG.queues.urgent_name)
    async_service.warm_up()
    assert broker.client.llen(CONFIG.queues.urgent_name) == 0
