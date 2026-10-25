"""Adım 21 — Docker ölçüm düzeninin Docker'sız denetlenebilen parçaları: plan (motor × indeks matrisi), kol adları,
indeks varyantının config'i ve yük ölçümlerinin ek geçerlilik ölçütleri (benchmark.measure_protocol)."""
from types import SimpleNamespace

import pandas as pd
import pytest

from app.config import load_config
from benchmark import docker_suite as ds
from benchmark import measure_protocol as mp


def test_plan_matrix_follows_user_decision():
    cfg = load_config()
    p = ds.plan(cfg)
    ids = [x["id"] for x in p]
    assert len(ids) == len(set(ids))                                     # her iş tek kimlikli
    by_job = {}
    for x in p:
        by_job.setdefault(x["job"], []).append(x)
    n_e, n_i = len(cfg.docker.engines), len(cfg.docker.index_variants.to_dict())
    for job, spec in ds.JOBS.items():
        expected = {"full": n_e * n_i, "index": n_i, "engine": n_e, "single": 1, "limited": 1, "calibrated": n_e}[spec["axes"]]
        assert len(by_job[job]) == expected, job
    assert set(by_job) == set(ds.ORDER) == set(ds.JOBS)


def test_arm_names_and_limited_cpus():
    cfg = load_config()
    assert ds.arm_name("api_latency", "scipy", "t015") == "motor_scipy/indeks_t015"
    assert ds.arm_name("engine_compare", "cpp_custom", "adim20") == "tum_motorlar/indeks_adim20"
    assert ds.arm_name("threshold_search", "scipy", "adim20") == "motor_scipy/indeksi_kendisi_kurar"
    assert ds.arm_name("pytest", "cpp_custom", "adim20") == "tek_kol"
    lim = [x for x in ds.plan(cfg) if x["job"] == "async_check_4w_cpus"][0]
    assert lim["cpus"] == cfg.docker.limited_cpus and lim["arm"].startswith(f"cpu_sinirli_{cfg.docker.limited_cpus}/")
    cal = [x for x in ds.plan(cfg) if x["job"] == "dispatch_check_calibrated"]
    assert {x["index"] for x in cal} == {"t015"} and all(f"tepe_{cfg.docker.dispatch_calibrated_peak}" in x["arm"] for x in cal)


def test_variant_config_overrides_index_and_engine():
    v = ds.variant_config("scipy", "t015")
    assert v.engine.selected == "scipy"
    assert v.kdtree.dual_threshold is False and v.kdtree.threshold_normalized == 0.15
    assert (v.cache.margin_gate_accept, v.cache.margin_gate_reject) == (0.63, 0.75)
    assert str(v.path("artifacts_dir")).endswith("artifacts_variants/t015")
    base = load_config()
    a = ds.variant_config("cpp_custom", "adim20")                      # adim20 = config'in kendisi
    assert a.threshold_squared("accept", 10) == base.threshold_squared("accept", 10)
    assert a.cache.margin_gate_accept == base.cache.margin_gate_accept


def _req(lateness_ms, treeshap_ms, n=50):
    t = pd.Series(range(n), dtype=float) * 0.01
    return pd.DataFrame({"phase": "tepe", "sched_t": t, "sent_t": t + lateness_ms / 1e3, "served": [False] * n,
                         "urgent_treeshap_ms": treeshap_ms, "run": 0, "condition": "c"})


def test_measure_protocol_criteria():
    P = SimpleNamespace(lateness_max_ms=10.0, treeshap_max_drift=0.05)
    ok = mp.check(_req(3, 2.0), None, P)
    assert ok["valid"] and ok["treeshap_drift"] is None                # ilk koşum: referans olur
    assert not mp.check(_req(40, 2.0), 2.0, P)["valid"]                 # istemci gecikmesi
    slow = mp.check(_req(3, 2.2), 2.0, P)                               # %10 yavaş
    assert not slow["valid"] and slow["ok_lateness"] and not slow["ok_treeshap_drift"]
    assert mp.check(_req(3, 2.08), 2.0, P)["valid"]                     # %4: sınırın altında


def test_retro_flags_uses_first_run_as_reference():
    P = SimpleNamespace(lateness_max_ms=10.0, treeshap_max_drift=0.05)
    R = pd.concat([_req(3, 2.0).assign(run=0), _req(80, 2.2).assign(run=1), _req(2, 2.03).assign(run=2)])
    F = mp.retro_flags(R, P)
    assert F.valid.tolist() == [True, False, True]


@pytest.mark.parametrize("peak", [660])
def test_dispatch_profile_peak_override(peak):
    from benchmark.dispatch_check import FULL_PROFILE
    prof = [(k, s, peak if k == "tepe" else r) for k, s, r in FULL_PROFILE]
    assert all(r == peak for k, _, r in prof if k == "tepe") and [s for _, s, _ in prof] == [s for _, s, _ in FULL_PROFILE]
