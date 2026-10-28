"""Adım 17 — Kilitli periyodik sevkiyat: Beat, kilit, geri basınç, son tarih, toplu sevkiyat.

Mantık testleri gerçek (geçici) bir broker Redis'i ve kuyruğa yazan sahte bir Celery uygulaması kullanır:
sahte uygulama her gönderimi kaydeder ve kuyruğun Redis listesine bir öğe ekler (LLEN gerçek davranır).
Uçtan uca test gerçek Beat + gerçek sevkiyat worker'ı + gerçek doğrulama worker'ı açar.

test_urgent_unaffected_by_verify bilerek DETERMİNİSTİK (kullanıcı kararı, adım 17): doğrulama işi hiçbir
yoldan acil kuyruğa giremez, acil worker'lar doğrulama kuyruğunu dinlemez, acil kuyruk derinken taze sevkiyat
yapılmaz. Gecikme farkı (doğrulama açık/kapalı) bu makinede gürültülü olduğu için testte değil, ölçümde
(benchmark/dispatch_check.py → results/step17_…) raporlanır.
"""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from app.config import load_config, write_variant
from app.tasks.celery_app import DISPATCH_TASK, URGENT_TASK, VERIFY_TASK, make_celery
from app.tasks.serialization import packb, shap_message
from app.tasks.verification import dispatch_verifications, read_ticks
from tests.test_async import CONFIG, REDIS, TempRedis, async_config, needs_artifacts, needs_redis, pop_task_messages

CODE_DIR = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ yardımcılar
class FakeCelery:
    """send_task'ı kaydeder ve hedef kuyruğun Redis listesine bir öğe ekler (LLEN gerçek kalır)."""

    def __init__(self, client, delay: float = 0.0):
        self.client, self.delay, self.sent = client, delay, []
        self._lock = threading.Lock()

    def send_task(self, name, args, queue, retry=False):
        if self.delay:
            time.sleep(self.delay)                    # gönderim süresi: okuma ile silme arasındaki pencere
        with self._lock:
            self.sent.append({"task": name, "queue": queue, "ids": [m["request_id"] for m in args[0]]})
        self.client.rpush(queue, b"x")


def fill_pending(client, cfg, scores: list[float], prefix: str = "r", key: str | None = None) -> list[str]:
    ids = []
    for i, s in enumerate(scores):
        rid = f"{prefix}{i:05d}"
        msg = shap_message(rid, np.zeros(4, np.float32), "v", "accept", s, np.zeros(4, np.float32))
        client.zadd(key or cfg.verification.pending_key, {packb(msg): s})
        ids.append(rid)
    return ids


def small_config(broker, cache, **queues):
    cfg = async_config(broker, cache)
    for k, v in {"verify_batch_size": 50, "verify_queue_max_batches": 2, "urgent_depth_threshold": 20,
                 "max_verification_delay_seconds": 100, **queues}.items():
        setattr(cfg.queues, k, v)
    return cfg


@pytest.fixture(scope="module")
def redis_pair_d(tmp_path_factory):
    if REDIS is None:
        pytest.skip("redis-server yok")
    tmp = tmp_path_factory.mktemp("redis_d")
    broker, cache = TempRedis(tmp, "64mb", "noeviction"), TempRedis(tmp, "64mb", "allkeys-lru")
    yield broker, cache
    broker.stop()
    cache.stop()


@pytest.fixture()
def bk(redis_pair_d):
    broker, cache = redis_pair_d
    broker.client.flushdb()
    yield broker, cache
    broker.client.flushdb()


# ------------------------------------------------------------------ yapılandırma
def test_beat_schedule_and_routes():
    app = make_celery(CONFIG)
    q = CONFIG.queues
    entry = app.conf.beat_schedule["dispatch-verifications"]
    assert entry["task"] == DISPATCH_TASK and entry["schedule"] == float(q.dispatch_interval_seconds)
    assert entry["options"]["queue"] == q.dispatch_name                      # acil kuyruğa (varsayılan) DÜŞMEZ
    assert entry["options"]["expires"] == float(q.dispatch_interval_seconds)  # birikmiş eski turlar koşmaz
    routes = app.conf.task_routes
    assert {routes[t]["queue"] for t in (URGENT_TASK, VERIFY_TASK, DISPATCH_TASK)} == \
        {q.urgent_name, q.verify_name, q.dispatch_name}                       # üç ayrı kuyruk


# ------------------------------------------------------------------ spec §10 testleri
@needs_redis
def test_dispatch_lock_prevents_double_processing(bk):
    broker, cache = bk
    cfg = small_config(broker, cache, verify_queue_max_batches=1000)       # tek turda hepsi sevk edilebilsin
    now = time.time()

    def run(use_lock):
        broker.client.flushdb()
        ids = fill_pending(broker.client, cfg, [now - 1 - i * 1e-3 for i in range(400)])
        app = FakeCelery(broker.client, delay=0.05)                         # 8 parti × 50 ms pencere
        threads = [threading.Thread(target=dispatch_verifications, args=(broker.client, app, cfg),
                                    kwargs={"use_lock": use_lock}) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        sent = [r for s in app.sent for r in s["ids"]]
        return ids, sent

    ids, sent = run(use_lock=True)
    assert sorted(sent) == sorted(ids)                                       # her kayıt TAM BİR kez
    ids, sent = run(use_lock=False)                                          # kontrol: kilitsiz aynı mantık
    assert len(sent) > len(set(sent)) == len(ids)                            # çift işleme oluşuyor


@needs_redis
def test_dispatch_skips_tick_when_lock_held(bk):
    broker, cache = bk
    cfg = small_config(broker, cache, dispatch_lock_blocking_seconds=0.2)
    fill_pending(broker.client, cfg, [time.time() - 1] * 10)
    held = broker.client.lock(cfg.queues.dispatch_lock_key, timeout=30)
    assert held.acquire()
    app = FakeCelery(broker.client)
    tick = dispatch_verifications(broker.client, app, cfg)
    held.release()
    assert tick["lock_acquired"] == 0 and app.sent == []                    # önceki tur sürüyor → atla
    assert read_ticks(broker.client, cfg)[-1]["lock_acquired"] == 0


@needs_redis
def test_overdue_dispatched_unconditionally(bk):
    broker, cache = bk
    cfg = small_config(broker, cache)
    now = 10_000.0
    overdue = fill_pending(broker.client, cfg, [now - 1000 + i for i in range(130)], prefix="old")
    fresh = fill_pending(broker.client, cfg, [now - 10 + i * 1e-3 for i in range(70)], prefix="new")
    for _ in range(25):
        broker.client.rpush(cfg.queues.urgent_name, b"u")                    # acil kuyruk derin (25 > 20)
    for _ in range(5):
        broker.client.rpush(cfg.queues.verify_name, b"v")                    # doğrulama kuyruğu da dolu
    app = FakeCelery(broker.client)
    tick = dispatch_verifications(broker.client, app, cfg, now=now)
    assert tick["overdue"] == 130 and tick["overdue_tasks"] == 3            # 50 + 50 + 30: parçalara bölündü
    assert [len(s["ids"]) for s in app.sent] == [50, 50, 30]
    assert [r for s in app.sent for r in s["ids"]] == overdue               # hepsi, en eski önce
    assert all(s["queue"] == cfg.queues.verify_name and s["task"] == VERIFY_TASK for s in app.sent)
    assert tick["backpressure"] == 1 and tick["fresh"] == 0                  # tazeler beklemede
    assert tick["pending_after"] == len(fresh)


@needs_redis
def test_backpressure_pauses_verify(bk):
    broker, cache = bk
    cfg = small_config(broker, cache)
    now = time.time()
    ids = fill_pending(broker.client, cfg, [now - 5 + i * 1e-3 for i in range(300)])
    app = FakeCelery(broker.client)
    for _ in range(21):
        broker.client.rpush(cfg.queues.urgent_name, b"u")
    t = dispatch_verifications(broker.client, app, cfg)                      # 21 > 20 → duraklat
    assert t["backpressure"] == 1 and t["fresh"] == 0 and app.sent == []
    broker.client.lpop(cfg.queues.urgent_name)                               # 20 = eşik → izin var
    t = dispatch_verifications(broker.client, app, cfg)
    assert t["backpressure"] == 0 and t["slots"] == 2 and t["fresh"] == 100 and t["fresh_tasks"] == 2
    t = dispatch_verifications(broker.client, app, cfg)                      # doğrulama kuyruğu dolu (2 parti)
    assert t["backpressure"] == 0 and t["slots"] == 0 and t["fresh"] == 0
    broker.client.lpop(cfg.queues.verify_name)                               # worker bir partiyi aldı
    t = dispatch_verifications(broker.client, app, cfg)
    assert t["slots"] == 1 and t["fresh"] == 50
    assert [r for s in app.sent for r in s["ids"]] == ids[:150]              # en eski önce, tekrar yok
    assert t["pending_after"] == 150


@needs_redis
def test_urgent_unaffected_by_verify(bk):
    broker, cache = bk
    cfg = small_config(broker, cache)
    now = time.time()
    fill_pending(broker.client, cfg, [now - 500 + i for i in range(120)] + [now - 1] * 120)
    # 1) gerçek Celery yönlendirmesi: sevkiyat yalnızca doğrulama kuyruğuna yazar
    app = make_celery(cfg)
    for _ in range(3):
        dispatch_verifications(broker.client, app, cfg, now=now)
        msgs = pop_task_messages(broker.client, cfg.queues.verify_name)
        assert msgs and all(m["task"] == VERIFY_TASK for m in msgs)
    assert broker.client.llen(cfg.queues.urgent_name) == 0                   # acil kuyruğa hiçbir şey girmedi
    assert pop_task_messages(broker.client, cfg.queues.urgent_name) == []
    # 2) worker havuzları ayrı kuyrukları dinler; Beat kuyruk dinlemez
    from app.tasks.workers_local import worker_command
    qflag = {r: worker_command(cfg, r, 1) for r in ("urgent", "verify", "dispatch")}
    assert {r: c[c.index("-Q") + 1] for r, c in qflag.items()} == \
        {"urgent": cfg.queues.urgent_name, "verify": cfg.queues.verify_name, "dispatch": cfg.queues.dispatch_name}
    assert "-Q" not in worker_command(cfg, "beat", 1)
    # 3) acil kuyruk derinken (eşik üstü) taze doğrulama sevk edilmez (yalnızca son tarihi geçenler)
    broker.client.flushdb()
    fill_pending(broker.client, cfg, [now - 1] * 100)
    for _ in range(cfg.queues.urgent_depth_threshold + 1):
        broker.client.rpush(cfg.queues.urgent_name, b"u")
    fake = FakeCelery(broker.client)
    assert all(dispatch_verifications(broker.client, fake, cfg)["fresh"] == 0 for _ in range(5))
    assert fake.sent == []


# ------------------------------------------------------------------ adım 23: sınıra yakınların önceliği (K27 #10)
@needs_redis
def test_near_boundary_dispatched_first(bk):
    broker, cache = bk
    cfg = small_config(broker, cache)
    assert cfg.verification.prioritize_near_boundary                       # sistem varsayılanı (adım 23)
    now = time.time()
    normal = fill_pending(broker.client, cfg, [now - 50 + i * 1e-3 for i in range(80)], prefix="n")   # daha eski
    near = fill_pending(broker.client, cfg, [now - 5 + i * 1e-3 for i in range(30)], prefix="b",
                        key=cfg.verification.pending_priority_key)
    app = FakeCelery(broker.client)
    t = dispatch_verifications(broker.client, app, cfg)                      # 2 parti × 50 = 100 yer
    sent = [r for s_ in app.sent for r in s_["ids"]]
    assert t["fresh"] == 100 and t["fresh_near"] == 30
    assert sent == near + normal[:70]                                        # önce sınıra yakınlar, sonra en eski normal
    assert t["pending_after"] == 10 and t["pending_near_after"] == 0


@needs_redis
def test_priority_keeps_deadline_and_backpressure(bk):
    broker, cache = bk
    cfg = small_config(broker, cache)
    now = 10_000.0
    old_n = fill_pending(broker.client, cfg, [now - 1000 + 2 * i for i in range(20)], prefix="on")
    old_b = fill_pending(broker.client, cfg, [now - 999 + 2 * i for i in range(20)], prefix="ob",
                        key=cfg.verification.pending_priority_key)
    fill_pending(broker.client, cfg, [now - 1] * 10, prefix="fb", key=cfg.verification.pending_priority_key)
    for _ in range(25):
        broker.client.rpush(cfg.queues.urgent_name, b"u")                    # geri basınç
    app = FakeCelery(broker.client)
    t = dispatch_verifications(broker.client, app, cfg, now=now)
    sent = [r for s_ in app.sent for r in s_["ids"]]
    # son tarihi geçenler iki kümeden koşulsuz, birleştirilmiş zaman sırasıyla (öncelik son tarihte uygulanmaz)
    assert sent == [x for pair in zip(old_n, old_b) for x in pair]
    assert t["overdue"] == 40 and t["backpressure"] == 1 and t["fresh"] == 0
    assert t["pending_near_after"] == 10                                      # taze öncelikliler de geri basınçta bekler


@needs_redis
def test_priority_off_reads_leftovers(bk):
    # öncelik kapatılsa da öncelikli kümede kalmış kayıtlar sevk edilir (kayıp yok)
    broker, cache = bk
    cfg = small_config(broker, cache)
    cfg.verification.prioritize_near_boundary = False
    near = fill_pending(broker.client, cfg, [time.time() - 1] * 5, prefix="b", key=cfg.verification.pending_priority_key)
    app = FakeCelery(broker.client)
    dispatch_verifications(broker.client, app, cfg)
    assert [r for s_ in app.sent for r in s_["ids"]] == near


@needs_artifacts
@needs_redis
def test_service_writes_near_boundary_to_priority_set(svc_d, redis_pair_d):
    from app.models.decision import is_near_boundary
    from tests.test_verification import _payloads, served_payloads
    broker, _ = redis_pair_d
    broker.client.flushdb()
    cfg = svc_d.config
    n_near = 0
    for f in served_payloads(_payloads(), 120):
        b = svc_d.predict_and_explain(f)
        assert b["explanation"]["stage"] == "preliminary"                   # öncelik sunumu DEĞİŞTİRMEZ (kapı yok)
        near = bool(is_near_boundary(np.array([b["probability"]]), svc_d.threshold, svc_d.band_delta)[0])
        assert b["explanation"]["verification_priority"] == ("near_boundary" if near else "normal")
        n_near += near
    assert 0 < n_near < 120
    assert broker.client.zcard(cfg.verification.pending_priority_key) == n_near
    assert broker.client.zcard(cfg.verification.pending_key) == 120 - n_near
    broker.client.flushdb()


# ------------------------------------------------------------------ uçtan uca: gerçek Beat
@pytest.fixture(scope="module")
def svc_d(redis_pair_d):
    from app.api.service import ExplainService
    broker, cache = redis_pair_d
    cfg = async_config(broker, cache)
    cfg.redis.dedup_enabled = False
    return ExplainService(cfg)


@needs_artifacts
@needs_redis
def test_real_beat_dispatches_without_manual_drain(svc_d, redis_pair_d, tmp_path):
    # Bitti kriteri: elle drain YOK — Beat + sevkiyat worker'ı + doğrulama worker'ı ön açıklamaları doğruluyor
    from tests.test_verification import _payloads, served_payloads
    broker, cache = redis_pair_d
    broker.client.flushdb()
    cfg = load_config()
    cfg.redis.broker_url, cfg.redis.cache_url = broker.url, cache.url
    cfg.queues.dispatch_interval_seconds = 1
    cfg.paths.workers_dir = str(tmp_path)
    variant = write_variant(cfg, tmp_path / "config_step17_test.yaml")
    env = {**os.environ, "FASTXAI_CONFIG": str(variant)}
    celery = str(Path(sys.executable).with_name("celery"))
    common = ["-P", "solo", "--without-gossip", "--without-mingle", "--loglevel=WARNING"]
    procs = [
        subprocess.Popen([celery, "-A", "app.tasks.celery_app", "worker", "-Q", cfg.queues.verify_name,
                          "-n", "t17verify@%h", *common], cwd=CODE_DIR, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen([celery, "-A", "app.tasks.celery_app", "worker", "-Q", cfg.queues.dispatch_name,
                          "-n", "t17dispatch@%h", *common], cwd=CODE_DIR,
                         env={**env, "FASTXAI_WORKER_ROLE": "dispatch"},
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen([celery, "-A", "app.tasks.celery_app", "beat", "--loglevel=WARNING", "--pidfile=",
                          "--schedule", str(tmp_path / "beat-schedule")], cwd=CODE_DIR, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    ]
    try:
        rids = [svc_d.predict_and_explain(f)["request_id"] for f in served_payloads(_payloads(), 10)]
        deadline = time.time() + 60
        while time.time() < deadline:
            got = [svc_d.get_explanation(r) for r in rids]
            if all(g["verification_status"] == "verified" for g in got):
                break
            time.sleep(0.2)
        assert all(g["stage"] == "final" and g["is_verified"] for g in got)
        ticks = read_ticks(broker.client, svc_d.config)
        assert ticks and sum(t["fresh"] for t in ticks) == 10 and all(t["lock_acquired"] == 1 for t in ticks)
        h = svc_d.health()["verification"]["dispatch"]
        assert h is not None and h["last_tick_age_seconds"] < 10 and h["pending_after"] == 0
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(timeout=20)
        broker.client.flushdb()
