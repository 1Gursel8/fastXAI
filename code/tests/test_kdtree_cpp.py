"""Adım 18 — C++ KD-Tree motoru: parite (spec §10 test_cpp_python_parity), derleme, bağlama.

Sözleşme testlerinin tamamı (eşik, eşitlik, sentinel, ε, boş ağaç, toplu = tekil …) test_kdtree_python.py'de
C++ motoru için de koşar (TREE_ENGINES). Burada C++'a özgü olanlar var. Gerçek sorgularla (val + test) tam
parite ölçümü: benchmark/cpp_check.py → results/step18_cpp_kdtree/.
"""
import math
import os

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(os.environ.get("FASTXAI_USE_CPP", "1") == "0", reason="FASTXAI_USE_CPP=0")

from app.config import load_config  # noqa: E402
from app.core.kdtree_python import BruteForceEngine, PurePythonKDTree, ScipyKDTree, make_engine  # noqa: E402

CONFIG = load_config()


def _index_or_skip():
    from app.core.router import load_index
    from app.models.xgboost_model import XGBModel, model_dir
    try:
        trees, meta = load_index(CONFIG, XGBModel.load(model_dir(CONFIG)).version)
    except Exception as e:                                          # artifact yoksa (yeni makine)
        pytest.skip(f"indeks yok: {e}")
    return trees, meta


def _jittered_queries(C: np.ndarray, n: int, sd: float, seed: int) -> np.ndarray:
    """Gerçek centroid'lerden sorgu: sürekli değerlere gürültü; sentinel (−1) ve 0/1 değerler korunur
    (katı bölmeler bozulmasın, K9/K11) — eşik içi hit, eşik sınırı ve miss karışık çıkar."""
    rng = np.random.default_rng(seed)
    Q = C[rng.choice(len(C), n, replace=True)].copy()
    cont = (Q != -1.0) & (Q != 0.0) & (Q != 1.0)
    Q[cont] = np.clip(Q[cont] + rng.normal(0, sd, cont.sum()), 0.0, 1.0)
    return Q.astype(np.float32)


@pytest.mark.parametrize("kind", ["accept", "reject"])
def test_cpp_python_parity(kind):
    """Spec §10 / §5 adım 10 uyarısı: aynı girdi → aynı centroid_id (ve aynı kareli mesafe, bit düzeyinde)."""
    from app.core.kdtree_cpp import CppKDTreeEngine
    trees, meta = _index_or_skip()
    C = trees[kind].centroids
    d = meta["d"]
    thr_sq = CONFIG.threshold_squared(kind, d)
    leaf = CONFIG.kdtree.leaf_size
    # sarsıntı sürekli eksen sayısına göre: beklenen uzaklık ≈ eşik → hem hit hem miss (adım 22: d = 6'da /3 hep hit veriyordu)
    n_cont = max(1, int(((C != -1.0) & (C != 0.0) & (C != 1.0)).any(axis=0).sum()))
    Q = _jittered_queries(C, 1500, sd=math.sqrt(thr_sq) / math.sqrt(n_cont), seed=7)
    cpp, scipy_, oracle = CppKDTreeEngine(C, leaf), ScipyKDTree(C, leaf), BruteForceEngine(C)
    ci, cs = cpp.nearest_batch(Q, thr_sq)
    si, ss = scipy_.nearest_batch(Q, thr_sq)
    np.testing.assert_array_equal(ci, si)
    np.testing.assert_array_equal(cs, ss)                            # inf'ler dahil, bit düzeyinde
    pure = PurePythonKDTree(C, leaf)
    for r in range(0, len(Q), 5):                                    # saf Python ve oracle yavaş: her 5. sorgu
        assert (int(ci[r]), float(cs[r]) if ci[r] != -1 else math.inf) == pure.nearest(Q[r], thr_sq)
        assert pure.nearest(Q[r], thr_sq) == oracle.nearest(Q[r], thr_sq)
    hit = ci != -1
    assert 0.2 < hit.mean() < 1.0                                    # sorgu kümesi hem hit hem miss içeriyor


def test_router_with_cpp_engine_matches_scipy():
    """Çalışan sistemin yolu: DualTreeRouter cpp_custom ile kurulunca scipy'li router'la aynı sonucu veriyor."""
    from app.core.router import DualTreeRouter
    trees, meta = _index_or_skip()
    rng = np.random.default_rng(3)
    Q = np.concatenate([_jittered_queries(trees[k].centroids, 600, 0.05, s) for k, s in (("accept", 1), ("reject", 2))])
    decisions = np.array(["ACCEPTED"] * 600 + ["REJECTED"] * 600)
    perm = rng.permutation(len(Q))
    Q, decisions = Q[perm], decisions[perm]
    out, original = {}, CONFIG.engine.selected
    try:
        for engine in ("scipy", "cpp_custom"):
            CONFIG.engine.selected = engine
            r = DualTreeRouter(trees["accept"], trees["reject"], CONFIG, meta["d"])
            assert r.trees["accept"].name == engine
            out[engine] = r.query_batch(decisions, Q)
            single = [r.query(dec, q) for dec, q in zip(decisions[:200], Q[:200])]
            assert [s.centroid_id for s in single] == out[engine]["centroid_id"][:200].tolist()
    finally:
        CONFIG.engine.selected = original                            # global config'i geri yükle
    for key in ("centroid_id", "squared_distance", "is_hit", "is_served"):
        np.testing.assert_array_equal(out["scipy"][key], out["cpp_custom"][key])


def test_build_flags_keep_canonical_arithmetic():
    """-ffp-contract=off olmadan derleyici s += diff*diff'i FMA'ya birleştirebilir → parite bozulur (K22)."""
    from app.core.kdtree_cpp import build_info
    flags = build_info()["build_flags"].split()
    assert "-ffp-contract=off" in flags and "-fno-fast-math" in flags and "-ffast-math" not in flags


def test_input_conversion_and_no_reference_to_caller_array():
    """float64 / bitişik olmayan girdi kabul edilir (forcecast); ağaç kendi kopyasını tuttuğu için çağıranın
    dizisi sonradan değişse de sonuç değişmez."""
    from app.core.kdtree_cpp import CppKDTreeEngine
    rng = np.random.default_rng(0)
    X = rng.random((400, 6))                                          # float64
    Xf = np.asfortranarray(X)                                          # bitişik değil (satır sırası)
    e = CppKDTreeEngine(Xf, 8)
    oracle = BruteForceEngine(X.astype(np.float32))
    q = rng.random(6)
    before = e.nearest(q, 0.5)
    assert before == oracle.nearest(q, 0.5)
    Xf[:] = 99.0                                                       # çağıranın dizisini boz
    assert e.nearest(q, 0.5) == before
    i, s = e.nearest_batch(rng.random((5, 6))[:, ::-1], 0.5)          # bitişik olmayan sorgular
    assert i.shape == (5,) and s.dtype == np.float64


def test_tree_structure_matches_python_tree():
    """Ağaç kurulumu saf Python motoruyla aynı: düğüm sayısı aynı (aynı bölme kuralı, aynı yaprak koşulu)."""
    from app.core.kdtree_cpp import CppKDTreeEngine
    rng = np.random.default_rng(5)
    for n, d, leaf in ((1000, 3, 4), (5000, 10, 32), (300, 52, 1)):
        X = rng.random((n, d)).astype(np.float32)
        X[rng.random(X.shape) < 0.2] = -1.0
        assert CppKDTreeEngine(X, leaf).node_count == len(PurePythonKDTree(X, leaf)._dim)


def test_make_engine_uses_cpp():
    assert make_engine("cpp_custom", np.zeros((3, 2), np.float32)).name == "cpp_custom"
