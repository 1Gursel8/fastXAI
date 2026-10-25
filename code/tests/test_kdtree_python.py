import math
import os

import numpy as np
import pytest

from app.core.kdtree_python import (
    MISS,
    BruteForceEngine,
    PurePythonKDTree,
    ScipyKDTree,
    make_engine,
)

TREE_ENGINES = [PurePythonKDTree, ScipyKDTree]
# Adım 18: C++ motoru da AYNI sözleşme testlerinden geçer (K13). FASTXAI_USE_CPP=0 iken atlanır.
if os.environ.get("FASTXAI_USE_CPP", "1") != "0":
    from app.core.kdtree_cpp import CppKDTreeEngine
    TREE_ENGINES.append(CppKDTreeEngine)


def random_points(n, d, seed=0, missing=0.0, binary_cols=0):
    """X_index'e benzeyen veri: [0,1] sürekli + ikili sütunlar + sentinel (−1) eksikler."""
    rng = np.random.default_rng(seed)
    X = rng.random((n, d)).astype(np.float32)
    if binary_cols:
        X[:, :binary_cols] = (rng.random((n, binary_cols)) < 0.5)
    if missing:
        X[rng.random((n, d)) < missing] = -1.0
    return X


def test_squared_distance_correctness():
    # spec §10 — bilinen noktalarla elle doğrulama (3-4-5 üçgeni → kareli mesafe 25)
    pts = np.array([[0.0, 0.0], [3.0, 4.0], [10.0, 10.0]], dtype=np.float32)
    for Engine in TREE_ENGINES + [BruteForceEngine]:
        e = Engine(pts, leaf_size=1)
        assert e.nearest([3.0, 4.0], 100.0) == (1, 0.0)
        idx, sq = e.nearest([0.0, 0.0], 30.0)
        assert idx == 0 and sq == 0.0
        idx, sq = e.nearest([0.0, 0.1], 30.0)
        assert idx == 0 and sq == pytest.approx(0.01, rel=1e-6)
        # karekök ALINMAZ: (0,8) → (3,4) uzaklığı 5, dönen değer 25 (kareli)
        idx, sq = e.nearest([0.0, 8.0], 30.0)
        assert idx == 1 and sq == pytest.approx(25.0)
        assert e.nearest([0.0, 8.0], 24.9) == MISS          # 25 > 24,9 → eşik dışı


@pytest.mark.parametrize("Engine", TREE_ENGINES)
@pytest.mark.parametrize("d,leaf_size", [(1, 4), (3, 1), (10, 32), (10, 5000), (52, 16)])
def test_matches_brute_force(Engine, d, leaf_size):
    pts = random_points(3000, d, seed=d, missing=0.1, binary_cols=min(2, d - 1) if d > 1 else 0)
    queries = random_points(300, d, seed=d + 100, missing=0.1, binary_cols=min(2, d - 1) if d > 1 else 0)
    oracle, eng = BruteForceEngine(pts), Engine(pts, leaf_size)
    thr_sq = (0.15 * math.sqrt(d)) ** 2 if 0.15 * math.sqrt(d) < 1 else 0.9
    for q in queries:
        assert eng.nearest(q, thr_sq) == oracle.nearest(q, thr_sq)


@pytest.mark.parametrize("Engine", TREE_ENGINES + [BruteForceEngine])
def test_threshold_inclusive_and_miss(Engine):
    pts = np.array([[0.0, 0.0], [1.0, 0.0]], dtype=np.float32)
    e = Engine(pts, leaf_size=1)
    assert e.nearest([0.5, 0.0], 0.25) == (0, 0.25)      # tam eşikte → hit (dahil), eşitlikte küçük indeks
    assert e.nearest([0.5, 0.0], 0.2499) == MISS          # eşik altı aday yok → miss
    idx, sq = e.nearest([5.0, 5.0], 1.0)
    assert idx == -1 and math.isinf(sq)


@pytest.mark.parametrize("Engine", TREE_ENGINES + [BruteForceEngine])
def test_tie_breaks_to_smallest_index(Engine):
    # aynı koordinatta birden fazla nokta (X_index'teki yığılmalar gibi)
    pts = np.array([[0.2, 0.2]] * 5 + [[0.9, 0.9]] * 3, dtype=np.float32)
    rng = np.random.default_rng(0)
    perm = rng.permutation(len(pts))
    pts = pts[perm]
    e = Engine(pts, leaf_size=2)
    idx, _ = e.nearest([0.2, 0.2], 0.1)
    expected = int(np.flatnonzero((pts == np.float32(0.2)).all(axis=1)).min())
    assert idx == expected


@pytest.mark.parametrize("Engine", TREE_ENGINES)
def test_sentinel_never_matches_present_value(Engine):
    # K9 — eksik (−1) ile dolu değer arasındaki mesafe ≥ 1 > eşik
    pts = np.array([[-1.0, 0.5], [0.0, 0.5]], dtype=np.float32)
    e = Engine(pts, leaf_size=1)
    thr_sq = (1.0 / math.sqrt(2) - 1e-6) ** 2 * 2         # d=2'de izin verilen en büyük eşik
    assert e.nearest([0.0, 0.5], thr_sq)[0] == 1
    assert e.nearest([-1.0, 0.5], thr_sq)[0] == 0
    assert e.nearest([0.05, 0.5], thr_sq)[0] == 1         # en yakın dolu nokta; sentinel'li değil


@pytest.mark.parametrize("Engine", TREE_ENGINES)
def test_epsilon_approximation_bound(Engine):
    pts = random_points(5000, 6, seed=3)
    queries = random_points(200, 6, seed=4)
    oracle, eng = BruteForceEngine(pts), Engine(pts, leaf_size=8)
    eps, thr_sq = 0.5, 10.0
    for q in queries:
        _, true_sq = oracle.nearest(q, thr_sq)
        idx, sq = eng.nearest(q, thr_sq, epsilon=eps)
        assert idx != -1
        assert sq <= true_sq * (1 + eps) ** 2 + 1e-12     # spec: en fazla (1+ε) kat uzak


@pytest.mark.parametrize("Engine", TREE_ENGINES + [BruteForceEngine])
def test_empty_and_wrong_dimension(Engine):
    e = Engine(np.empty((0, 3), dtype=np.float32))
    assert e.nearest([0.0, 0.0, 0.0], 1.0) == MISS
    e = Engine(random_points(10, 3))
    with pytest.raises(ValueError):
        e.nearest([0.0, 0.0], 1.0)


@pytest.mark.parametrize("Engine", TREE_ENGINES)
def test_all_identical_points_become_single_leaf(Engine):
    pts = np.full((100, 4), 0.3, dtype=np.float32)
    e = Engine(pts, leaf_size=2)
    assert e.nearest([0.3] * 4, 0.01) == (0, 0.0)


def test_batch_matches_single():
    pts = random_points(2000, 10, seed=5, missing=0.1)
    qs = random_points(100, 10, seed=6, missing=0.1)
    for Engine in TREE_ENGINES + [BruteForceEngine]:
        e = Engine(pts, 16)
        bi, bs = e.nearest_batch(qs, 0.225)
        for k, q in enumerate(qs):
            i, s = e.nearest(q, 0.225)
            assert bi[k] == i and (bs[k] == s or (math.isinf(bs[k]) and math.isinf(s)))


def test_make_engine_and_cpp_fallback(monkeypatch):
    pts = random_points(50, 3)
    assert make_engine("python_pure", pts).name == "python_pure"
    assert make_engine("scipy", pts).name == "scipy"
    # adım 18: modül derliyse C++ motoru; FASTXAI_USE_CPP=0 ya da modül yoksa scipy'ye düşülür (spec §3.3)
    if os.environ.get("FASTXAI_USE_CPP", "1") != "0":
        assert make_engine("cpp_custom", pts).name == "cpp_custom"
    import sys
    monkeypatch.setitem(sys.modules, "app.core.kdtree_cpp", None)          # modül yokmuş gibi
    assert make_engine("cpp_custom", pts).name == "scipy"
    monkeypatch.delitem(sys.modules, "app.core.kdtree_cpp")
    monkeypatch.setenv("FASTXAI_USE_CPP", "0")
    assert make_engine("cpp_custom", pts).name == "scipy"
    with pytest.raises(ValueError):
        make_engine("magic", pts)


@pytest.mark.parametrize("Engine", TREE_ENGINES)
def test_tie_saturation_many_identical_points(Engine):
    # ScipyKDTree'nin TIE_K (8) adayından fazla özdeş nokta: doğru en küçük indeks bulunmalı
    rng = np.random.default_rng(1)
    pts = rng.random((500, 3)).astype(np.float32)
    dup_rows = np.sort(rng.choice(500, 40, replace=False))
    pts[dup_rows] = -1.0                                   # 40 özdeş "tamamen eksik" kayıt
    e = Engine(pts, leaf_size=4)
    assert e.nearest([-1.0, -1.0, -1.0], 0.1) == (int(dup_rows[0]), 0.0)


def test_canonical_distance_is_sequential_float64():
    from app.core.kdtree_python import squared_distances
    rng = np.random.default_rng(2)
    P = rng.random((50, 13)).astype(np.float32).astype(np.float64)
    q = rng.random(13).astype(np.float32).astype(np.float64)
    seq = []
    for row in P:
        s = 0.0
        for k in range(13):
            diff = row[k] - q[k]
            s += diff * diff      # çarpma (K13): `** 2` libm pow() çağırır; glibc'de son hanede farklı (adım 21 bulgusu)
        seq.append(s)
    assert squared_distances(P, q).tolist() == seq         # bit düzeyinde aynı
