import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.pipeline.feature_selection import (
    discretize,
    information_gain,
    partition_profile,
    select_features,
    vif_of_candidate,
)


@pytest.fixture
def config():
    cfg = load_config()
    cfg.feature_selection.vif_sample_rows = 5000
    return cfg


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    n = 6000
    a = rng.normal(size=n)
    b = rng.normal(size=n)
    gender_f = (rng.random(n) < 0.6).astype(float)
    X = pd.DataFrame({
        "strong": a,
        "strong_copy": a + rng.normal(scale=0.01, size=n),   # 'strong' ile çoklu doğrusal
        "medium": b,
        "gender_F": gender_f,
        "gender_M": 1 - gender_f,                             # gender_F'nin tümleyeni
        "noise1": rng.normal(size=n),
        "noise2": rng.normal(size=n),
        "constant": np.ones(n),
    })
    logit = 2.0 * a + 1.0 * b + 0.8 * gender_f
    labels = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return X, labels


def test_feature_selection_ratio(data, config):
    # spec §10 — kümülatif oran sağlanıyor ve [min, max] sınırlarına uyuluyor
    X, labels = data
    fs = config.feature_selection
    fs.required_information_ratio, fs.min_features, fs.max_features = 0.80, 1, 10
    res = select_features(X, labels, config)
    assert res["information_ratio_reached"] >= 0.80
    assert fs.min_features <= res["d"] <= fs.max_features
    # oran sağlandıktan sonra fazladan sütun eklenmemeli
    ratios = [c["cumulative_ratio"] for c in res["details"]]
    assert all(r < 0.80 for r in ratios[:-1])


def test_max_features_caps(data, config):
    X, labels = data
    fs = config.feature_selection
    fs.required_information_ratio, fs.min_features, fs.max_features = 0.999, 1, 2
    res = select_features(X, labels, config)
    assert res["d"] == 2 and res["stopped_by"] == "max_features"


def test_min_features_enforced(data, config):
    X, labels = data
    fs = config.feature_selection
    fs.required_information_ratio, fs.min_features, fs.max_features = 0.01, 3, 10
    assert select_features(X, labels, config)["d"] == 3


def test_vif_removes_collinear_keeps_higher_ig(data, config):
    X, labels = data
    res = select_features(X, labels, config)
    kept = {"strong", "strong_copy"} & set(s["feature"] for s in res["details"])
    assert len(kept) <= 1
    assert any(r["reason"] == "vif" and r["feature"] in ("strong", "strong_copy")
               for r in res["rejected_top"])


def test_binary_complement_deduplicated_not_vif(data, config):
    X, labels = data
    res = select_features(X, labels, config)
    chosen = [s["feature"] for s in res["details"]]
    assert not ({"gender_F", "gender_M"} <= set(chosen))
    for s in res["details"]:
        if s["binary"]:
            assert s["vif"] is None                       # ikililer VIF'ten muaf


def test_constant_column_not_candidate(data, config):
    X, labels = data
    res = select_features(X, labels, config)
    assert "constant" not in res["ig_ranking_top30"]


def test_selection_is_deterministic(data, config):
    X, labels = data
    assert select_features(X, labels, config) == select_features(X, labels, config)


def test_nan_gets_own_bin_and_counts_as_information():
    # Eksiklik etiketle ilişkiliyse IG bunu yakalamalı (K9 ile tutarlı)
    rng = np.random.default_rng(1)
    n = 5000
    labels = (rng.random(n) < 0.3).astype(int)
    s = pd.Series(rng.normal(size=n))
    s[labels == 1] = np.nan                              # eksiklik tamamen etiketi belirliyor
    codes = discretize(s, 10)
    assert (codes == -1).sum() == (labels == 1).sum()
    ig = information_gain(pd.DataFrame({"s": s}), labels, 10)["s"]
    assert ig > 0.5                                      # H(etiket) ≈ 0.61 nat'ın büyük kısmı


def test_vif_of_candidate_values():
    rng = np.random.default_rng(2)
    x = rng.normal(size=2000)
    assert vif_of_candidate(x, np.empty((2000, 0))) == 1.0
    assert vif_of_candidate(rng.normal(size=2000), x[:, None]) < 1.1
    assert vif_of_candidate(x + rng.normal(scale=0.05, size=2000), x[:, None]) > 100


def test_partition_profile_counts_binary_and_missing_patterns():
    X = pd.DataFrame({"c": [1.0, np.nan, 2.0, np.nan], "b": [0.0, 0.0, 1.0, 1.0]})
    prof = partition_profile(X, ["c", "b"], np.array([0, 0, 1, 1]))
    assert prof["all"]["n_partitions"] == 4              # (dolu,0) (NaN,0) (dolu,1) (NaN,1)
    assert prof["accept"]["n_partitions"] == 2


def test_safe_corr_constant_input_no_warning():
    import warnings
    from app.pipeline.feature_selection import safe_corr
    with warnings.catch_warnings():
        warnings.simplefilter("error")                   # herhangi bir uyarı testi düşürür
        assert safe_corr(np.zeros(100), np.arange(100.0)) == 0.0
        assert safe_corr(np.array([1.0, np.nan, 3.0]), np.array([2.0, 5.0, 6.0])) == pytest.approx(1.0)


def test_rare_binary_duplicate_detected_even_if_constant_in_vif_sample(config):
    # Nadir ikili sütun (6000 satırda 15 adet 1) ve tam kopyası. VIF örneklemi 100 satır:
    # örneklemde sütun büyük olasılıkla hep 0'dır. Kopya tespiti yine de yapılmalı.
    import warnings
    rng = np.random.default_rng(3)
    n = 6000
    rare = np.zeros(n)
    rare[rng.choice(n, 15, replace=False)] = 1.0
    X = pd.DataFrame({"a": rng.normal(size=n), "rare": rare, "rare_copy": rare.copy()})
    labels = np.where(rare == 1, 1, (rng.random(n) < 1 / (1 + np.exp(-2 * X["a"]))).astype(int))
    fs = config.feature_selection
    fs.vif_sample_rows, fs.min_features, fs.max_features = 100, 1, 10
    fs.required_information_ratio = 0.999
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        res = select_features(X, labels, config)
    chosen = set(res["selected_features"])
    assert not ({"rare", "rare_copy"} <= chosen)
    assert any(r["reason"] == "binary_duplicate" for r in res["rejected_top"])
