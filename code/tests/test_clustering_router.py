import math

import numpy as np
import pytest

from app.config import load_config
from app.core.clustering import aggregate_model_space, member_drift, partition_ids, sequential_clustering
from app.core.router import ACCEPT, REJECT, DualTreeRouter, TreeIndex, load_index, save_index


@pytest.fixture
def config(tmp_path):
    cfg = load_config()
    cfg.paths.artifacts_dir = str(tmp_path)
    cfg.engine.selected = "scipy"
    return cfg


NO_BIN = np.array([False, False])


# ------------------------------------------------------------------ sıralı kümeleme
def test_points_within_threshold_join_and_mean_updates():
    X = np.array([[0.0, 0.0], [0.2, 0.0], [5.0, 5.0]], dtype=np.float32)
    C, labels, n, _ = sequential_clustering(X, threshold_squared=0.25, binary_mask=NO_BIN, sentinel=-1.0)
    assert labels.tolist() == [0, 0, 1]
    assert n.tolist() == [2, 1]
    np.testing.assert_allclose(C[0], [0.1, 0.0], atol=1e-7)          # koşan ortalama
    np.testing.assert_allclose(C[1], [5.0, 5.0])


def test_threshold_inclusive_in_clustering():
    X = np.array([[0.0, 0.0], [0.5, 0.0]], dtype=np.float32)
    _, labels, _, _ = sequential_clustering(X, 0.25, NO_BIN, -1.0)
    assert labels.tolist() == [0, 0]                                   # 0,25 ≤ 0,25 → katılır
    _, labels, _, _ = sequential_clustering(X, 0.2499, NO_BIN, -1.0)
    assert labels.tolist() == [0, 1]


def test_order_dependence_and_determinism():
    rng = np.random.default_rng(0)
    X = rng.random((400, 3)).astype(np.float32)
    a = sequential_clustering(X, 0.05, np.zeros(3, bool), -1.0)
    b = sequential_clustering(X, 0.05, np.zeros(3, bool), -1.0)
    for u, v in zip(a, b):
        np.testing.assert_array_equal(u, v)                            # aynı sıra → aynı sonuç
    c = sequential_clustering(X[::-1].copy(), 0.05, np.zeros(3, bool), -1.0)
    assert len(c[0]) != len(a[0]) or not np.array_equal(c[0], a[0])   # sıra değişince sonuç değişebilir


def test_clusters_are_partition_pure():
    # eksik (−1) ve ikili sütunlar: farklı bölmeler asla aynı kümeye girmez (K9, K11)
    X = np.array([[0.30, -1.0, 0.0],
                  [0.31, 0.50, 0.0],    # sütun 1 dolu → farklı bölme
                  [0.32, -1.0, 1.0],    # ikili sütun farklı → farklı bölme
                  [0.29, -1.0, 0.0]],   # 0 ile aynı bölme, yakın → katılır
                 dtype=np.float32)
    binary = np.array([False, False, True])
    C, labels, n, cpart = sequential_clustering(X, 0.225, binary, -1.0)
    assert labels.tolist() == [0, 1, 2, 0]
    assert C[0, 1] == -1.0 and C[0, 2] == 0.0                         # sentinel ve ikili değer tam korunur
    assert len(set(cpart.tolist())) == 3
    pids = partition_ids(X, binary, -1.0)
    assert pids[0] == pids[3] and len(set(pids.tolist())) == 3


def test_tie_goes_to_smallest_centroid():
    X = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, 0.0]], dtype=np.float32)
    _, labels, _, _ = sequential_clustering(X, 0.3, NO_BIN, -1.0)
    assert labels.tolist() == [0, 1, 0]                                # iki centroid'e de 0,25 → küçük indeks


def test_every_point_assigned_and_counts_consistent():
    rng = np.random.default_rng(1)
    X = rng.random((1000, 4)).astype(np.float32)
    X[rng.random((1000, 4)) < 0.2] = -1.0
    C, labels, n, _ = sequential_clustering(X, 0.05, np.zeros(4, bool), -1.0)
    assert labels.min() >= 0 and labels.max() == len(C) - 1
    assert n.sum() == len(X)
    np.testing.assert_array_equal(np.bincount(labels), n)


def test_member_drift_reports_distance_to_final_centroid():
    X = np.array([[0.0], [0.4], [0.8]], dtype=np.float32)
    C, labels, _, _ = sequential_clustering(X, 0.17, np.zeros(1, bool), -1.0)
    # 0 → c0; 0,4 → c0 (0,16 ≤ 0,17), c0=0,2; 0,8 → c0'a 0,36 > 0,17 → c1
    assert labels.tolist() == [0, 0, 1]
    np.testing.assert_allclose(member_drift(X, labels, C), [0.04, 0.04, 0.0], atol=1e-6)


# ------------------------------------------------------------------ model uzayı (K7)
def test_aggregate_model_space_nan_majority_rule():
    XM = np.array([[1.0, np.nan, 0.0],
                   [3.0, np.nan, 1.0],
                   [5.0, 7.0, 1.0],     # küme 0: 3 üye, sütun 1'de 2/3 NaN → NaN
                   [2.0, 4.0, 0.0],
                   [np.nan, 6.0, 0.0]], dtype=np.float32)   # küme 1: sütun 0'da 1/2 NaN → ortalama
    labels = np.array([0, 0, 0, 1, 1])
    out = aggregate_model_space(XM, labels, 2, nan_majority=0.5)
    assert out[0, 0] == pytest.approx(3.0)
    assert np.isnan(out[0, 1])
    assert out[0, 2] == pytest.approx(2 / 3)                           # one-hot kesirli ortalama (K7)
    assert out[1, 0] == pytest.approx(2.0)                             # %50 NaN → çoğunluk değil → ortalama
    assert out[1, 1] == pytest.approx(5.0)


# ------------------------------------------------------------------ yönlendirici
def tiny_index(kind, centroids, margins, offset):
    centroids = np.asarray(centroids, np.float32)
    shap = np.tile(np.arange(4, dtype=np.float32) + offset, (len(centroids), 1))
    return TreeIndex(kind, centroids, shap, np.asarray(margins, float), np.ones(len(centroids), np.int64))


@pytest.fixture
def router(config):
    config.kdtree.dual_threshold = False
    config.kdtree.threshold_normalized = 0.15
    config.cache.margin_gate_enabled = True
    config.cache.margin_gate = 0.7
    acc = tiny_index(ACCEPT, [[0.1, 0.1], [0.9, 0.9]], [0.2, 0.95], offset=0.0)
    rej = tiny_index(REJECT, [[0.1, 0.1]], [0.3], offset=100.0)
    return DualTreeRouter(acc, rej, config, d=2)


def test_dual_tree_routing(router):
    # spec §10 — ACCEPTED → accept_tree, REJECTED → reject_tree
    a = router.query("ACCEPTED", np.array([0.1, 0.1], np.float32))
    r = router.query("REJECTED", np.array([0.1, 0.1], np.float32))
    assert a.tree_kind == ACCEPT and r.tree_kind == REJECT
    assert a.shap[0] == 0.0 and r.shap[0] == 100.0                     # açıklama doğru ağaçtan
    with pytest.raises(ValueError):
        router.query("MAYBE", np.zeros(2, np.float32))


def test_rejected_never_matches_accept_centroid(router):
    # reject_tree'de (0,9; 0,9) yok → onay ağacındaki centroid'e çok yakın olsa da miss
    r = router.query("REJECTED", np.array([0.9, 0.9], np.float32))
    assert not r.is_hit and r.centroid_id == -1 and r.shap is None


def test_margin_gate(router, config):
    hit_ok = router.query("ACCEPTED", np.array([0.1, 0.1], np.float32))
    hit_fragile = router.query("ACCEPTED", np.array([0.9, 0.9], np.float32))
    assert hit_ok.is_hit and hit_ok.is_served and hit_ok.shap is not None
    assert hit_fragile.is_hit and not hit_fragile.is_served and hit_fragile.shap is None   # marj 0,95 > 0,7
    config.cache.margin_gate_enabled = False
    assert router.query("ACCEPTED", np.array([0.9, 0.9], np.float32)).is_served


def test_single_and_dual_threshold_modes(config):
    acc = tiny_index(ACCEPT, [[0.0, 0.0]], [0.1], 0.0)
    rej = tiny_index(REJECT, [[0.0, 0.0]], [0.1], 0.0)
    q = np.array([0.25, 0.0], np.float32)                              # kareli mesafe 0,0625
    config.kdtree.dual_threshold = False
    config.kdtree.threshold_normalized = 0.15                          # kareli eşik 0,045 → miss
    rt = DualTreeRouter(acc, rej, config, d=2)
    assert not rt.query("ACCEPTED", q).is_hit and not rt.query("REJECTED", q).is_hit
    config.kdtree.dual_threshold = True
    config.kdtree.threshold_normalized_accept = 0.15                   # 0,045 → miss
    config.kdtree.threshold_normalized_reject = 0.20                   # 0,08 → hit
    rt = DualTreeRouter(acc, rej, config, d=2)
    assert not rt.query("ACCEPTED", q).is_hit and rt.query("REJECTED", q).is_hit


def test_query_batch_matches_single(router):
    rng = np.random.default_rng(0)
    Q = rng.random((200, 2)).astype(np.float32)
    dec = np.where(rng.random(200) < 0.4, "REJECTED", "ACCEPTED")
    b = router.query_batch(dec, Q)
    for i in range(200):
        s = router.query(dec[i], Q[i])
        assert (b["is_hit"][i], b["is_served"][i], b["centroid_id"][i]) == (s.is_hit, s.is_served, s.centroid_id)


def test_cache_hit_returns_no_shap_call(router, monkeypatch):
    # K8 / spec §10 en kritik test: hit yolunda TreeSHAP ASLA çağrılmaz
    from app.tasks import shap_engine

    def boom(*a, **k):
        raise AssertionError("Hit yolunda TreeSHAP çağrıldı!")
    monkeypatch.setattr(shap_engine.ShapEngine, "explain", boom)
    monkeypatch.setattr(shap_engine.ShapEngine, "explain_one", boom)
    res = router.query("ACCEPTED", np.array([0.1, 0.1], np.float32))
    assert res.is_served and res.shap is not None


def test_save_load_roundtrip_and_model_version(router, config):
    trees = {ACCEPT: router.index[ACCEPT], REJECT: router.index[REJECT]}
    save_index(config, trees, {"model_version": "abc123", "d": 2})
    loaded, meta = load_index(config, "abc123")
    np.testing.assert_array_equal(loaded[ACCEPT].centroid_shap, trees[ACCEPT].centroid_shap)
    np.testing.assert_array_equal(loaded[REJECT].centroids, trees[REJECT].centroids)
    with pytest.raises(ValueError):
        load_index(config, "other")


def test_dual_gate_per_tree(config):
    # K15 — dual_gate açıkken her ağaç kendi kapısını kullanır; kapalıyken ortak kapı
    acc = tiny_index(ACCEPT, [[0.1, 0.1]], [0.65], 0.0)
    rej = tiny_index(REJECT, [[0.1, 0.1]], [0.65], 0.0)
    q = np.array([0.1, 0.1], np.float32)
    config.cache.margin_gate_enabled = True
    config.cache.dual_gate = True
    config.cache.margin_gate_accept, config.cache.margin_gate_reject = 0.60, 0.75
    rt = DualTreeRouter(acc, rej, config, d=2)
    assert not rt.query("ACCEPTED", q).is_served           # 0,65 > 0,60
    assert rt.query("REJECTED", q).is_served                # 0,65 ≤ 0,75
    b = rt.query_batch(np.array(["ACCEPTED", "REJECTED"]), np.vstack([q, q]))
    assert b["is_served"].tolist() == [False, True]
    config.cache.dual_gate = False
    config.cache.margin_gate = 0.70
    rt = DualTreeRouter(acc, rej, config, d=2)
    assert rt.query("ACCEPTED", q).is_served and rt.query("REJECTED", q).is_served


def test_select_gates_largest_gate_under_target():
    from benchmark.gate_selection import select_gates
    curves = {"accept": {"n_queries": 100, "points": [
                  {"gate": 0.5, "served_rate": 0.2, "critical_discrepancy": 0.15},
                  {"gate": 0.6, "served_rate": 0.3, "critical_discrepancy": 0.25},   # tam hedefte → kabul
                  {"gate": 0.7, "served_rate": 0.4, "critical_discrepancy": 0.30}]},
              "reject": {"n_queries": 50, "points": [
                  {"gate": 0.5, "served_rate": 0.4, "critical_discrepancy": 0.10},
                  {"gate": 0.8, "served_rate": 0.6, "critical_discrepancy": 0.20}]}}
    sel = select_gates(curves, 0.25)
    assert sel["accept"]["gate"] == 0.6 and sel["reject"]["gate"] == 0.8
    assert sel["overall"]["served_rate"] == pytest.approx((0.3 * 100 + 0.6 * 50) / 150, abs=1e-4)
    with pytest.raises(ValueError):
        select_gates(curves, 0.05)
