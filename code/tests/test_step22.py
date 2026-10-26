"""Adım 22 — güvenlik payı kuralı (K27 #2), S1/S2 servis seçenekleri (K19), sınıra-yakınlık kapısı, yük üreteci,
kol tanımları ve ideal seçim kuralı."""
import copy
import math

import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.core.gate_rule import gate_curve, select_gate, wilson_interval

CONFIG = load_config()
ART = CONFIG.path("artifacts_dir")
HAS_ART = (ART / "index" / "index_meta.json").exists() and (ART / "reports" / "results_offline_test.csv").exists()


# ------------------------------------------------------------------ kapı kuralı
def test_wilson_interval_known_values():
    lo, hi = wilson_interval(25, 100, 0.95)
    assert lo == pytest.approx(0.1754, abs=1e-3) and hi == pytest.approx(0.3430, abs=1e-3)
    assert wilson_interval(0, 0) == (0.0, 1.0)
    lo, hi = wilson_interval(0, 50)
    assert lo == pytest.approx(0.0, abs=1e-12) and hi > 0


def test_wilson_rule_is_stricter_than_point_rule():
    rng = np.random.default_rng(0)
    n = 4000
    hit = np.ones(n, bool)
    margin = rng.uniform(0, 1, n)
    top1 = rng.uniform(0, 1, n) > margin * 0.4             # marj büyüdükçe yanlış oranı artar
    pts = gate_curve(hit, margin, top1)
    p = select_gate(pts, 0.25, "point")
    w = select_gate(pts, 0.25, "wilson_upper", 0.95)
    assert w["gate"] <= p["gate"]
    assert wilson_interval(w["n_wrong"], w["n_served"])[1] <= 0.25
    # nokta kuralının seçtiği kapı Wilson kuralında üst sınırı aşabilir
    assert p["critical_discrepancy"] <= 0.25


def test_point_rule_default_unchanged():
    # eski noktalar (n_wrong alanı olmadan) aynı sonucu vermeli (adım 13–21 sonuçları aynen üretilir)
    pts = [{"gate": 0.5, "critical_discrepancy": 0.2, "served_rate": 0.1, "n_served": 10},
           {"gate": 0.6, "critical_discrepancy": 0.25, "served_rate": 0.2, "n_served": 20},
           {"gate": 0.7, "critical_discrepancy": 0.3, "served_rate": 0.3, "n_served": 30}]
    assert select_gate(pts, 0.25)["gate"] == 0.6
    with pytest.raises(ValueError):
        select_gate(pts, 0.25, "yok")


def test_threshold_loss_respects_query_mask():
    from app.core.router import TreeIndex
    from app.core.threshold_optimizer import ThresholdLoss
    from app.pipeline.normalization import IndexScaler
    cfg = copy.deepcopy(CONFIG)
    cfg.engine.selected = "brute_force"
    sc = IndexScaler(1, 99, -1.0)
    sc.features = ["a", "b"]
    sc.binary = {"a": False, "b": False}
    C = np.array([[0.1, 0.1], [0.9, 0.9]], np.float32)
    shap = np.array([[1.0, 0.1], [0.1, 1.0]], np.float32)
    tree = TreeIndex("accept", C, shap, np.array([0.1, 0.1]), np.array([1, 1]))
    Q = np.array([[0.1, 0.1], [0.9, 0.9], [0.1, 0.11]], np.float32)
    S = np.array([[1, 0], [0, 1], [1, 0]], np.float32)
    full = ThresholdLoss(cfg, sc, ["accept"], {"accept": (Q, S)}, 0.25, fixed_trees={"accept": tree},
                         gate_rule=("point", 0.95)).evaluate(0.05)
    masked = ThresholdLoss(cfg, sc, ["accept"], {"accept": (Q, S)}, 0.25, fixed_trees={"accept": tree},
                           gate_rule=("point", 0.95),
                           query_mask={"accept": np.array([True, False, True])}).evaluate(0.05)
    assert full["per_tree"]["accept"]["n_served"] == 3
    assert masked["per_tree"]["accept"]["n_served"] == 2


# ------------------------------------------------------------------ servis seçenekleri (S1 / S2 / sınır kapısı)
@pytest.fixture(scope="module")
def raw_rows():
    if not HAS_ART:
        pytest.skip("gerçek artifact'lar yok")
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits
    raw = load_raw(CONFIG)
    ids = load_splits(CONFIG)["test"]
    raw = raw[raw["SK_ID_CURR"].isin(ids.iloc[:300])].reset_index(drop=True)
    off = pd.read_csv(ART / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    return raw, off


def payload(row):
    return {k: (None if (isinstance(v, float) and math.isnan(v)) else (v.item() if hasattr(v, "item") else v))
            for k, v in row.drop(["SK_ID_CURR", "TARGET"]).items()}


def test_s1_cache_disabled_always_treeshap(raw_rows):
    """S1: cache.enabled false + sync → KD-Tree yok, her istek kendi TreeSHAP'ını alır (stage final)."""
    from app.api.service import build_service
    cfg = copy.deepcopy(CONFIG)
    cfg.cache.enabled = False
    svc = build_service(cfg, explain_mode="sync", result_store="memory")
    assert svc.router is None and svc.health()["cache_enabled"] is False
    raw, off = raw_rows
    for i in range(30):
        r = svc.predict_and_explain(payload(raw.iloc[i]))
        e = r["explanation"]
        assert e["stage"] == "final" and e["source"] == "computed" and e["served_reason"] == "cache_disabled"
        assert r["decision"] == off.loc[int(raw.iloc[i]["SK_ID_CURR"]), "decision"]
        assert e["top_reasons"] is not None and e["centroid_id"] is None


def test_boundary_gate_withholds_near_boundary(raw_rows):
    from app.api.service import build_service
    from app.models.decision import is_near_boundary, load_record
    cfg = copy.deepcopy(CONFIG)
    cfg.cache.boundary_gate = True
    svc = build_service(cfg, explain_mode="sync", result_store="memory")
    rec = load_record(CONFIG, svc.model_version)
    raw, off = raw_rows
    n_near_hidden = 0
    for i in range(len(raw)):
        r = svc.predict_and_explain(payload(raw.iloc[i]))
        o = off.loc[int(raw.iloc[i]["SK_ID_CURR"])]
        near = bool(is_near_boundary(np.array([r["probability"]]), rec["decision_threshold"], rec["band"]["delta"])[0])
        served = r["explanation"]["source"] == "cache"
        if near:
            assert not served
            if o["is_served"]:
                n_near_hidden += 1
                assert r["explanation"]["served_reason"] == "near_boundary"
        else:
            assert served == bool(o["is_served"])
    assert n_near_hidden > 0


# ------------------------------------------------------------------ yük üreteci ve kollar
def test_open_loop_schedule_rates():
    from benchmark.run_tests import build_schedule
    s = build_schedule([["a", 100, 2], ["b", 0, 1], ["c", 50, 2]])
    assert len(s) == 300
    assert s[0] == (0.0, "a") and s[200][1] == "c" and s[200][0] == pytest.approx(3.0)


def test_arm_specs_one_factor_at_a_time():
    from benchmark.ablation import arm_specs
    S = {s["name"]: s for s in arm_specs()}
    base = S["base"]
    keys = ("d", "scale", "pool", "boundary", "rule", "target")
    for name, s in S.items():
        if name == "base":
            continue
        diff = [k for k in keys if s[k] != base[k]] + (["extra_features"] if s.get("extra_features") else [])
        assert 1 <= len(diff) <= 2, (name, diff)      # kural kolu: kural + hedef birlikte (sabit pay)
    assert base["rule"] == "wilson_upper" and base["target"] == 0.25


def test_system_sequence_rotates_and_warms():
    from benchmark.system_compare import groups, sequence
    G = groups(CONFIG, None)
    seq = sequence("kapali_dongu", G["kapali_dongu"])
    assert len(seq) == 3 * len(G["kapali_dongu"])
    first_sys = [c["system"] for c, rep, new, warm in seq if new]
    assert first_sys[:4] != first_sys[4:8]                  # sistem sırası tekrarlar arasında döner
    assert all(warm for c, rep, new, warm in seq if new)


def test_selection_rule_prefers_cheaper_within_ci(tmp_path, monkeypatch):
    """Seçim: en çok kapsam; en iyinin GA alt sınırının üstündekiler eşit → en az bellek."""
    import json
    from benchmark import ideal_selection as I
    rows = {"a": (0.60, 0.59, 400, 30.0), "b": (0.595, 0.585, 100, 30.0), "c": (0.50, 0.49, 50, 30.0)}
    base = {"accept": {"critical_discrepancy": 0.2, "critical_discrepancy_wilson": [0.18, 0.24], "served_rate": 0.5},
            "reject": {"critical_discrepancy": 0.2, "critical_discrepancy_wilson": [0.18, 0.24], "served_rate": 0.5}}
    specs = []
    (tmp_path / "arms").mkdir()
    for n, (sr, lo, mem, p99) in rows.items():
        specs.append({"name": n, "group": "x", "label": n, "rule": "wilson_upper", "target": 0.25})
        r = {"val": {"overall": {"served_rate": sr, "served_rate_ci": [lo, sr + 0.01], "critical_discrepancy": 0.2,
                                 "top1_served": 0.8, "top3_served": 0.5, "cosine_served": 0.9, "kendall_served": 0.5},
                     **base}, "index_memory_mb": mem, "n_centroids_total": 1,
             "latency_single_us": {"overall": {"p50_us": 5.0, "p99_us": p99}},
             "build": {"accept": {"seconds": {"clustering": 1, "centroid_shap": 1}}},
             "t_norm": {"accept": 0.1, "reject": 0.1}, "gates": {"accept": 0.7, "reject": 0.8}, "d": 10,
             "features": []}
        (tmp_path / "arms" / f"{n}.json").write_text(json.dumps(r))
    monkeypatch.setattr(I, "work_dir", lambda c: tmp_path)
    monkeypatch.setattr(I, "all_specs", lambda c: specs)
    monkeypatch.setattr("benchmark.report_style.RESULTS_DIR", tmp_path / "results")
    ideal = I.select(CONFIG)
    assert ideal["spec"]["name"] == "b"
    assert ideal["rule"]["best_coverage_arm"] == "a"


def test_step22_report_regenerates_from_data():
    """Adım 22'nin bütün görselleri yalnızca kayıtlı veriden üretilebiliyor (K19)."""
    from benchmark import report_style as rs
    if not (rs.RESULTS_DIR / "step22_karsilastirmalar" / "bilesenler" / "data" / "step22_arms.csv").exists():
        pytest.skip("adım 22 verisi yok")
    from benchmark.generate_reports import REPORTS
    out = REPORTS["step22"]()
    pngs = [p for p in out if p.suffix == ".png"]
    assert len(pngs) >= 50 and all(p.exists() for p in out)
