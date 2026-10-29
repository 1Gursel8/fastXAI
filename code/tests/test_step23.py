"""Adım 23 — yük ölçümü düzeneğinin kuralları: kırılma noktası (K30 #4, D15), yapılandırma dosyası adı (D16), disk
denetimi (D14 #3, D17). Docker gerektirmez."""
import pandas as pd
import pytest

from app.config import load_config
from benchmark import e2e_compare as ec
from benchmark import system_compare as sc
from benchmark.k30_summary import breakpoints

CONFIG = load_config()


def _levels(rows):
    return pd.DataFrame(rows, columns=["system", "rep", "rate", "processed_share", "ready_p95_all_ms", "valid",
                                       "ready_per_s"])


def test_breakpoint_requires_criterion_and_validity():
    L = _levels([("S", 0, 100, 1.0, 5, True, 100), ("S", 0, 200, 1.0, 50, True, 200),
                 ("S", 0, 300, 1.0, 60, False, 290),          # ölçütü sağlıyor ama geçersiz → dayanılmış sayılmaz
                 ("S", 0, 400, 0.5, float("inf"), False, 200)])
    B = breakpoints(L, CONFIG)
    r = B[B.rep == 0].iloc[0]
    assert r.sustained_rate == 200 and r.first_failing_rate == 300 and not r.first_failing_valid
    assert r.first_failing_reason.startswith("geçersiz")


def test_breakpoint_failing_criterion_and_median_row():
    L = _levels([("S", 0, 100, 1.0, 5, True, 100), ("S", 0, 200, 0.97, 50, True, 194),   # işlenen < %98
                 ("S", 1, 100, 1.0, 5, True, 100), ("S", 1, 200, 1.0, 150, True, 200),   # p95 > 100 ms
                 ("S", 2, 100, 1.0, 5, True, 100), ("S", 2, 200, 1.0, 20, True, 200)])
    B = breakpoints(L, CONFIG)
    per = B[B.rep != "ortanca"].set_index("rep")
    assert list(per.sustained_rate) == [100, 100, 200]
    assert per.loc[0, "first_failing_reason"] == "ölçüt" and per.loc[1, "first_failing_reason"] == "ölçüt"
    med = B[B.rep == "ortanca"].iloc[0]
    assert med.sustained_rate == 100 and med.sustained_min == 100 and med.sustained_max == 200


def test_sysconf_name_has_no_slash():
    assert sc.sysconf_name("S1", "s1_alti/S1") == "S1__s1_alti__S1"
    assert sc.sysconf_name("S3api4", "tarama_S3api4") == "S3api4__tarama_S3api4"


def test_ensure_disk_stops_when_prune_is_not_enough(monkeypatch):
    calls = []
    monkeypatch.setattr(ec.subprocess, "run", lambda args, **kw: calls.append(args))
    monkeypatch.setattr(ec, "free_gb", lambda: ec.MIN_FREE_GB - 0.5)
    with pytest.raises(RuntimeError):
        ec.ensure_disk(lambda m: None)
    # yalnızca izin verilen iki temizlik (K28 #5): adsız volume'lar ve derleme önbelleği
    assert [c[:3] for c in calls] == [["docker", "volume", "prune"], ["docker", "builder", "prune"]]


def test_ensure_disk_passes_when_enough(monkeypatch):
    monkeypatch.setattr(ec.subprocess, "run", lambda *a, **kw: pytest.fail("temizlik gerekmezdi"))
    monkeypatch.setattr(ec, "free_gb", lambda: ec.MIN_FREE_GB + 1)
    assert ec.ensure_disk(lambda m: None)["pruned"] is False
    seq = iter([ec.MIN_FREE_GB - 1, ec.MIN_FREE_GB + 2])
    monkeypatch.setattr(ec.subprocess, "run", lambda *a, **kw: None)
    monkeypatch.setattr(ec, "free_gb", lambda: next(seq))
    assert ec.ensure_disk(lambda m: None)["pruned"] is True
