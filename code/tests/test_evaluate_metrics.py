import numpy as np
import pytest

from benchmark.evaluate_metrics import (
    all_metrics,
    cosine_similarity,
    kendall_tau,
    rmse,
    summarize,
    top1_match,
    topk_overlap,
)
from benchmark.hypothesis_test import pair_distances, same_partition


A = np.array([[0.5, -0.3, 0.1, 0.0],
              [0.2, 0.2, -0.9, 0.1]])


def test_identical_vectors_are_perfect():
    m = all_metrics(A, A.copy(), k=3)
    np.testing.assert_allclose(m["cosine"], 1.0)
    np.testing.assert_allclose(m["rmse"], 0.0)
    assert m["top1_match"].all()
    np.testing.assert_allclose(m["top3_overlap"], 1.0)
    np.testing.assert_allclose(m["kendall_tau"], 1.0)


def test_cosine_sign_and_zero_vector():
    np.testing.assert_allclose(cosine_similarity(A, -A), -1.0)
    z = np.zeros_like(A)
    np.testing.assert_allclose(cosine_similarity(A, z), 0.0)   # sıfır vektör → 0, hata yok


def test_top1_uses_absolute_value():
    a = np.array([[0.1, -0.9, 0.5]])
    b = np.array([[0.1, 0.8, 0.5]])                 # işaret farklı, en büyük |katkı| aynı sütun
    assert top1_match(a, b)[0]
    c = np.array([[0.9, 0.1, 0.5]])
    assert not top1_match(a, c)[0]


def test_topk_overlap_is_set_based():
    a = np.array([[5.0, 4.0, 3.0, 0.1, 0.0]])
    b = np.array([[3.0, 5.0, 4.0, 0.0, 0.1]])       # aynı ilk 3, farklı sıra
    assert topk_overlap(a, b, 3)[0] == 1.0
    c = np.array([[5.0, 0.0, 0.0, 4.0, 3.0]])       # yalnızca 1 ortak
    assert topk_overlap(a, c, 3)[0] == pytest.approx(1 / 3)


def test_rmse_value():
    a = np.array([[1.0, 1.0]]); b = np.array([[0.0, 0.0]])
    assert rmse(a, b)[0] == pytest.approx(1.0)


def test_kendall_reversed_order():
    a = np.array([[1.0, 2.0, 3.0, 4.0]]); b = np.array([[4.0, 3.0, 2.0, 1.0]])
    assert kendall_tau(a, b)[0] == pytest.approx(-1.0)


def test_summarize():
    s = summarize({"x": np.array([1.0, 2.0, 3.0]), "y": np.array([True, False, True])})
    assert s["n"] == 3 and s["x"]["mean"] == 2.0 and s["y"]["mean"] == pytest.approx(0.6667, abs=1e-4)


def test_pair_distances_and_same_partition():
    X = np.array([[0.0, 0.0], [3.0, 4.0], [-1.0, 0.5], [-1.0, 0.2]], dtype=np.float32)
    d = pair_distances(X, np.array([0, 2]), np.array([1, 3]))
    np.testing.assert_allclose(d, [5.0, 0.3], atol=1e-6)
    same = same_partition(X, np.array([0, 2, 0]), np.array([1, 3, 2]), sentinel=-1.0)
    assert same.tolist() == [True, True, False]


def test_top1_margin_ratio():
    from benchmark.hypothesis_test import top1_margin_ratio
    s = np.array([[0.1, -1.0, 0.5], [0.9, -1.0, 0.0], [0.0, 0.0, 0.0]])
    np.testing.assert_allclose(top1_margin_ratio(s), [0.5, 0.9, 1.0])   # sıfır vektör → 1 (kırılgan say)


def test_diagnose_top1_gating_and_index_split():
    from benchmark.hypothesis_test import diagnose_top1
    names = ["f0", "f1", "f2"]
    cached = np.array([[1.0, 0.1, 0.0],    # net marj (0,1) → isabet
                       [1.0, 0.95, 0.0],   # kırılgan marj (0,95) → isabetsiz
                       [0.0, 0.0, 1.0]])   # top-1 index dışı sütunda
    true = np.array([[0.9, 0.2, 0.0],
                     [0.9, 1.0, 0.0],
                     [0.0, 0.1, 0.8]])
    d = diagnose_top1(cached, true, names, ["f0", "f1"], gates=[1.0, 0.5])
    assert d["top1_match"] == pytest.approx(2 / 3, abs=1e-4)
    assert d["a_true_top1_in_index"]["share"] == pytest.approx(2 / 3, abs=1e-4)
    g = {r["gate"]: r for r in d["c_margin_gating"]}
    assert g[1.0]["served_share"] == 1.0
    assert g[0.5]["served_share"] == pytest.approx(2 / 3, abs=1e-4)   # kırılgan olan elendi
    assert g[0.5]["top1_match_served"] == 1.0


def test_stratified_pairs_fill_bins_and_respect_edges():
    from benchmark.hypothesis_test import stratified_pairs
    rng = np.random.default_rng(0)
    X = rng.random((2000, 3)).astype(np.float32)
    # chunk küçük: havuz birden fazla parçada taranır, bin sayacı parçalar arasında doğru birikmeli
    strata, seen = stratified_pairs(rng, X, unit=0.5, edges_rel=[0.5, 1.0, 2.0],
                                    pool_size=200_000, per_bin=200, chunk=500)
    assert len(strata) == 4
    assert seen < 200_000                               # bin'ler dolunca havuz taraması erken durmalı
    for lo, hi, i, j, dist in strata:
        assert len(i) <= 200 and (i != j).all()
        assert ((dist >= lo * 0.5) & (dist <= (hi if np.isfinite(hi) else 99) * 0.5)).all()
    assert all(len(s[2]) == 200 for s in strata[:3])   # yakın bin'ler de doldu


def test_ordered_topk_and_any_change():
    from benchmark.offline_eval import ordered_topk
    a = np.array([[0.1, -0.9, 0.5, 0.3]])
    np.testing.assert_array_equal(ordered_topk(a, 3), [[1, 2, 3]])
    b = np.array([[0.1, -0.9, 0.3, 0.5]])                 # aynı küme, 2. ve 3. yer değişti
    assert (ordered_topk(a, 3) != ordered_topk(b, 3)).any()   # sıralı tanım → "değişim var"
    assert topk_overlap(a, b, 3)[0] == 1.0                    # küme tanımı → "değişim yok"


def test_summarize_rows_rates():
    import pandas as pd
    from benchmark.offline_eval import summarize_rows
    df = pd.DataFrame({"top1_match": [1.0, 0.0, 1.0, np.nan], "any_top3_change": [0.0, 1.0, 1.0, np.nan],
                       "top3_overlap": [1.0, 1 / 3, 2 / 3, np.nan], "kendall_tau": [1.0, 0.5, 0.0, np.nan],
                       "cosine": [1.0, 0.0, 0.5, np.nan], "rmse": [0.0, 0.1, 0.2, np.nan]})
    s = summarize_rows(df, np.array([True, True, True, False]))
    assert s["n"] == 3 and s["top1_match"] == pytest.approx(0.6667, abs=1e-4)
    assert s["critical_discrepancy_rate"] == pytest.approx(0.3333, abs=1e-4)
    assert summarize_rows(df, np.zeros(4, bool)) == {"n": 0}
