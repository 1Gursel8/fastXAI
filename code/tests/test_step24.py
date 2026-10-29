"""Adım 24 — arayüz yığını: istek başına sistem seçimi (K29 E, api.allow_system_override), /about (K23 #6),
Bulgular sayfasının kaynak dosyası (K31) ve yük senaryosu profilleri.

Redis gerektiren testler test_async'in geçici redis-server düzeneğini kullanır.
"""
import pytest

from app.config import load_config
from tests.test_async import (CONFIG, async_config, needs_artifacts, needs_redis, payloads,  # noqa: F401 (fixture)
                              pop_task_messages, redis_pair)


@pytest.fixture(scope="module")
def demo_service(redis_pair):
    from app.api.service import ExplainService
    broker, cache = redis_pair
    cfg = async_config(broker, cache, dedup_enabled=False)
    cfg.api.allow_system_override = True
    return ExplainService(cfg)


@needs_artifacts
def test_system_override_is_off_by_default():
    from app.api.service import InputError, build_service
    assert load_config().api.allow_system_override is False          # ölçüm yolları bunu kullanmaz
    svc = build_service(load_config(), explain_mode="sync", result_store="memory")
    with pytest.raises(InputError):
        svc._system_plan("S1")
    assert svc._system_plan(None) == (True, "sync")


@needs_artifacts
@needs_redis
def test_each_system_takes_its_own_path(demo_service, payloads, redis_pair):
    broker, _ = redis_pair
    q = CONFIG.queues.urgent_name
    pop_task_messages(broker.client, q)
    sid, feats, served = next(p for p in payloads if p[2])           # S3'te ön açıklama sunulan bir başvuru
    s1 = demo_service.predict_and_explain(feats, system="S1")
    e1 = s1["explanation"]
    assert e1["system"] == "S1" and e1["stage"] == "final" and e1["source"] == "computed"
    assert e1["served_reason"] == "cache_disabled" and "treeshap" in s1["timings_ms"]
    assert pop_task_messages(broker.client, q) == []                # S1 kuyruğa atmaz
    s2 = demo_service.predict_and_explain(feats, system="S2")
    e2 = s2["explanation"]
    assert e2["system"] == "S2" and e2["stage"] == "pending" and e2["served_reason"] == "cache_disabled"
    assert len(pop_task_messages(broker.client, q)) == 1             # S2 acil kuyrukta
    s3 = demo_service.predict_and_explain(feats, system="S3")
    e3 = s3["explanation"]
    assert e3["system"] == "S3" and e3["stage"] == "preliminary" and e3["source"] == "cache"
    assert pop_task_messages(broker.client, q) == []                # S3 ön açıklama: acil kuyruk yok
    assert s1["decision"] == s2["decision"] == s3["decision"]          # karar sistemden bağımsız
    # sistem verilmezse servisin kendi davranışı (S3) — adım 23 ölçümleriyle aynı yol
    s0 = demo_service.predict_and_explain(feats)
    assert "system" not in s0["explanation"] and s0["explanation"]["stage"] == "preliminary"
    # S1'in açıklaması senkron TreeSHAP ile aynı; GET kaydı da final
    got = demo_service.get_explanation(s1["request_id"])
    assert got["stage"] == "final" and got["top_reasons"] == e1["top_reasons"]


@needs_artifacts
@needs_redis
def test_unknown_system_rejected(demo_service, payloads):
    from app.api.service import InputError
    with pytest.raises(InputError):
        demo_service.predict_and_explain(payloads[0][1], system="S9")


@needs_artifacts
def test_about_reports_live_settings():
    from app.api.service import build_service
    svc = build_service(load_config(), explain_mode="sync", result_store="memory")
    a = svc.about()
    c = load_config()
    assert a["model_version"] == svc.model_version and a["engine"]["selected"] == c.engine.selected
    assert a["engine"]["leaf_size"] == c.kdtree.leaf_size
    assert a["index"]["d"] == len(a["index"]["features"]) and a["index"]["margin_gate"]["accept"] == svc.router.gate_for("accept")
    assert a["config"]["verification"]["verification_rate"] == c.verification.verification_rate
    assert a["versions"]["xgboost"]


def test_findings_file_is_complete():
    """K31: Bulgular sayfasının tek kaynağı; her görsel results/'ta var, her bulgunun zorunlu alanları dolu."""
    from dashboard.findings import REQUIRED_FIELDS, load_findings, missing_images
    F = load_findings()
    assert len(F["sections"]) >= 7
    for sec in F["sections"]:
        for item in sec["items"]:
            for f in REQUIRED_FIELDS:
                assert str(item.get(f, "")).strip(), f"{item.get('id')}: {f} boş"
    assert missing_images(F) == []


def test_scenario_profiles_are_short_and_ordered():
    from benchmark.site_host import scenario_profiles
    P = scenario_profiles(load_config())
    assert set(P) == {"s1_alti", "s1_ustu"}
    assert P["s1_alti"]["peak"] < P["s1_ustu"]["peak"]
    for p in P.values():
        assert p["n_cycles"] == 1 and sum(p["cycle"]) <= 300
