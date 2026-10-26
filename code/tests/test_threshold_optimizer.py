"""Adım 20 — golden-section eşik optimizasyonu: algoritma (C++ ve Python yedeği), parite, arama aralığı (K9),
kapı kuralı, kayıp fonksiyonu (sabit indeksle sentetik veri) ve dynamic_threshold seçiminin router'a uygulanması."""
import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from app.config import load_config
from app.core.gate_rule import gate_curve, select_gate
from app.core.router import ACCEPT, REJECT, TreeIndex, load_router, save_index
from app.core.threshold_optimizer import (GR, ThresholdLoss, apply_selection, golden_section_search, search_bounds,
                                          threshold_cap, threshold_squared_for)

CPP = os.environ.get("FASTXAI_USE_CPP", "1") != "0"
BACKENDS = ["python"] + (["cpp"] if CPP else [])


@pytest.fixture
def config(tmp_path):
    cfg = load_config()
    cfg.paths.artifacts_dir = str(tmp_path)
    cfg.engine.selected = "scipy"
    return cfg


# ------------------------------------------------------------------ algoritma
@pytest.mark.parametrize("backend", BACKENDS)
def test_golden_section_finds_minimum(backend):
    res = golden_section_search(lambda x: (x - 0.3) ** 2, 0.0, 1.0, 1e-3, 100, backend=backend)
    assert res["backend"] == backend and res["converged"]
    assert abs(res["x"] - 0.3) < 1e-3
    assert res["b"] - res["a"] <= 1e-3
    # her iterasyonda tam bir yeni değerlendirme: 2 başlangıç + n_iterations
    assert len(res["evaluations"]) == 2 + res["n_iterations"]


@pytest.mark.parametrize("backend", BACKENDS)
def test_golden_section_matches_grid(backend):
    """Tek-modlu ama türevi olmayan (kırık) bir kayıpta ızgaranın en iyisine bir ızgara adımı içinde."""
    f = lambda x: abs(x - 0.137) + (0.5 if x > 0.2 else 0.0)            # noqa: E731
    grid = np.round(np.arange(0.05, 0.2501, 0.01), 4)
    best = grid[np.argmin([f(x) for x in grid])]
    res = golden_section_search(f, 0.05, 0.25, 1e-3, 100, backend=backend)
    assert abs(res["x"] - best) <= 0.01


@pytest.mark.skipif(not CPP, reason="FASTXAI_USE_CPP=0")
@pytest.mark.parametrize("f", [lambda x: (x - 0.21) ** 2, lambda x: -math.floor(40 * min(x, 0.4 - x)),
                               lambda x: 1.0, lambda x: abs(x - 0.0731)])
def test_cpp_python_golden_parity(f):
    """C++ ve Python aynı noktaları aynı sırayla dener ve aynı sonucu verir (bit düzeyinde) — eşitlikli kayıplarda da."""
    a = golden_section_search(f, 0.05, 0.25, 1e-3, 100, backend="cpp")
    b = golden_section_search(f, 0.05, 0.25, 1e-3, 100, backend="python")
    for k in ("x", "a", "b", "n_iterations", "converged"):
        assert a[k] == b[k], k
    assert a["evaluations"] == b["evaluations"]


@pytest.mark.parametrize("backend", BACKENDS)
def test_golden_tie_follows_spec_else_branch(backend):
    """Sabit kayıpta (fc == fd) spec'in else dalı: aralık her adımda üst uca doğru daralır."""
    res = golden_section_search(lambda x: 0.0, 0.0, 1.0, 1e-3, 100, backend=backend)
    assert res["x"] > 1.0 - 1e-3
    assert all(e["a"] <= f["a"] for e, f in zip(res["evaluations"], res["evaluations"][1:]))


@pytest.mark.parametrize("backend", BACKENDS)
def test_golden_max_iterations_and_invalid_args(backend):
    res = golden_section_search(lambda x: x, 0.0, 1.0, 1e-9, 3, backend=backend)
    assert res["n_iterations"] == 3 and not res["converged"]
    assert res["b"] - res["a"] == pytest.approx(GR ** 3, rel=1e-12)
    for lo, hi, tol, it in ((1.0, 0.0, 1e-3, 10), (0.0, 1.0, 0.0, 10), (0.0, 1.0, 1e-3, -1)):
        with pytest.raises((ValueError, RuntimeError)):
            golden_section_search(lambda x: x, lo, hi, tol, it, backend=backend)


@pytest.mark.parametrize("backend", BACKENDS)
def test_loss_exception_propagates(backend):
    def bad(x):
        raise KeyError("kayıp hatası")
    with pytest.raises(KeyError):
        golden_section_search(bad, 0.0, 1.0, 1e-3, 10, backend=backend)


# ------------------------------------------------------------------ arama aralığı (K9)
def test_search_bounds_spec_and_k9(config):
    lo, hi = search_bounds(config, 10, 0.15)
    assert lo == pytest.approx(0.05) and hi == pytest.approx(0.25)
    # d = 52: K9 sınırı 1/√52 ≈ 0,1387 → üst uç sınırın bir tolerans altında
    lo, hi = search_bounds(config, 52, 0.15)
    assert hi == pytest.approx(1 / math.sqrt(52) - config.threshold_optimizer.tolerance)
    assert hi * math.sqrt(52) < config.normalization.sentinel_gap
    assert threshold_cap(config, 10) == pytest.approx(1 / math.sqrt(10))


def test_threshold_squared_for_matches_config_and_rejects_k9(config):
    config.kdtree.dual_threshold = False
    config.kdtree.threshold_normalized = 0.15
    assert threshold_squared_for(config, 10, 0.15) == config.threshold_squared("accept", 10)
    with pytest.raises(ValueError):
        threshold_squared_for(config, 10, 0.32)                         # 0,32·√10 > 1


# ------------------------------------------------------------------ kapı kuralı
def test_gate_rule_largest_gate_under_target_or_none():
    hit = np.array([True, True, True, True, False])
    margin = np.array([0.3, 0.5, 0.6, 0.9, np.nan])
    top1 = np.array([True, True, False, True, False])
    pts = gate_curve(hit, margin, top1, grid=[0.4, 0.55, 0.65, 1.0])
    assert [p["n_served"] for p in pts] == [1, 2, 3, 4]
    assert select_gate(pts, 0.0)["gate"] == 0.55                       # 3. noktada ilk yanlış
    assert select_gate(pts, 0.25)["gate"] == 1.0                       # 1/4 = 0,25 ≤ hedef
    assert select_gate([{"gate": 0.5, "critical_discrepancy": 0.5, "served_rate": 0.1, "n_served": 1}], 0.25) is None


# ------------------------------------------------------------------ kayıp fonksiyonu (sabit indeks)
def _fixed_setup():
    # 2 boyut; iki centroid: biri net (marj 0,1), biri kırılgan (marj 0,9)
    shap = np.array([[1.0, 0.1], [1.0, 0.9]], dtype=np.float32)
    tree = TreeIndex(ACCEPT, np.array([[0.0, 0.0], [1.0, 1.0]], np.float32), shap, np.array([0.1, 0.9]),
                     np.array([5, 5]))
    Xq = np.array([[0.05, 0.0], [0.0, 0.3], [1.0, 1.05], [0.6, 0.6]], np.float32)
    shap_q = np.array([[2.0, 0.0], [2.0, 0.0], [0.0, 2.0], [2.0, 0.0]], np.float32)   # 3. sorguda ana neden farklı
    return tree, Xq, shap_q


def test_threshold_loss_fixed_index(config):
    tree, Xq, shap_q = _fixed_setup()
    # kural açıkça "point": küçük örnekte Wilson (adım 22 config'i) hiçbir kapıyı geçirmez; burada sınanan kayıp mekaniği
    L = ThresholdLoss(config, SimpleNamespace(d=2), [ACCEPT], {ACCEPT: (Xq, shap_q)}, 0.25,
                      fixed_trees={ACCEPT: tree}, gate_rule=("point", 0.95))
    # t = 0,04 → eşik 0,0566: 1. ve 3. sorgu hit (0,05); 3.'nün centroid'i kırılgan (marj 0,9) ve ana nedeni yanlış
    # → hedef (%25) ancak onu dışarıda bırakan kapıyla (g < 0,9) sağlanır
    r = L.evaluate(0.04)["per_tree"][ACCEPT]
    assert r["hit_rate"] == 0.5 and r["n_served"] == 1 and r["critical_discrepancy"] == 0.0 and r["gate"] < 0.9
    # t = 0,25 → eşik 0,354: 1., 2. ve 3. sorgu hit; 3.'nün centroid'i kırılgan ve yanlış → kapı onu dışarıda bırakır
    out = L.evaluate(0.25)
    r = out["per_tree"][ACCEPT]
    assert r["hit_rate"] == 0.75 and r["n_served"] == 2 and r["gate"] < 0.9
    assert out["loss"] == -0.5 and L(0.25) == -0.5
    assert len(L.records) == 3 and L.records[0]["mode"] == "fixed_index"


def test_threshold_loss_requires_one_mode(config):
    tree, Xq, shap_q = _fixed_setup()
    with pytest.raises(ValueError):
        ThresholdLoss(config, SimpleNamespace(d=2), [ACCEPT], {ACCEPT: (Xq, shap_q)}, 0.25)


# ------------------------------------------------------------------ dynamic_threshold: seçim router'a uygulanır
def test_dynamic_selection_applied_on_load(config):
    tree, _, _ = _fixed_setup()
    rej = TreeIndex(REJECT, tree.centroids, tree.centroid_shap, tree.centroid_margin, tree.n_members)
    sel = {"dual_threshold": True, "threshold_normalized": {ACCEPT: 0.07, REJECT: 0.11},
           "margin_gate": {ACCEPT: 0.75, REJECT: 0.82}}
    save_index(config, {ACCEPT: tree, REJECT: rej}, {"model_version": "v", "d": 2, "dynamic_threshold": {"selection": sel}})
    config.kdtree.dual_threshold = False
    rt = load_router(config, "v")
    assert config.kdtree.dual_threshold and config.cache.dual_gate
    assert rt.threshold_squared[ACCEPT] == pytest.approx((0.07 * math.sqrt(2)) ** 2)
    assert rt.threshold_squared[REJECT] == pytest.approx((0.11 * math.sqrt(2)) ** 2)
    assert rt.gate_for(ACCEPT) == 0.75 and rt.gate_for(REJECT) == 0.82


def test_apply_selection_common_threshold(config):
    apply_selection(config, {"dual_threshold": False, "threshold_normalized": 0.1,
                             "margin_gate": {ACCEPT: 0.6, REJECT: 0.7}})
    assert not config.kdtree.dual_threshold and config.kdtree.threshold_normalized == 0.1
    assert config.threshold_squared(ACCEPT, 10) == config.threshold_squared(REJECT, 10)


# ------------------------------------------------------------------ ölçüm yardımcıları
def test_local_maxima_counts_plateaus_once():
    from benchmark.threshold_search import local_maxima
    assert local_maxima([0.1, 0.3, 0.3, 0.2]) == [1]
    assert local_maxima([0.1, 0.4, 0.2, 0.5, 0.1]) == [1, 3]
    assert local_maxima([0.5, 0.4, 0.3]) == [0]
