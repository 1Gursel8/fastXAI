import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.pipeline.splitting import (
    SPLIT_NAMES,
    check_no_overlap,
    load_splits,
    make_splits,
    select,
    splits_dir,
)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def synthetic():
    n = 10_000
    rng = np.random.default_rng(0)
    ids = pd.Series(np.arange(100_000, 100_000 + n))
    y = pd.Series((rng.random(n) < 0.08).astype(np.int8))
    return ids, y


def test_no_split_overlap(synthetic, config):
    ids, y = synthetic
    splits = make_splits(ids, y, config)
    check_no_overlap(splits, ids)   # hata vermemeli
    sets = [set(splits[n]) for n in SPLIT_NAMES]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            assert not sets[i] & sets[j]
    assert set().union(*sets) == set(ids)


def test_split_proportions_and_stratification(synthetic, config):
    ids, y = synthetic
    splits = make_splits(ids, y, config)
    n = len(ids)
    expected = {"fit": 0.6 * 0.85, "val": 0.6 * 0.15, "centroid_pool": 0.2, "test": 0.2}
    y_by_id = pd.Series(y.to_numpy(), index=ids)
    for name, share in expected.items():
        assert abs(len(splits[name]) / n - share) < 0.002
        assert abs(y_by_id.loc[splits[name]].mean() - y.mean()) < 0.005


def test_split_is_deterministic(synthetic, config):
    ids, y = synthetic
    a, b = make_splits(ids, y, config), make_splits(ids, y, config)
    for name in SPLIT_NAMES:
        pd.testing.assert_series_equal(a[name], b[name])


def test_split_preserves_original_order(synthetic, config):
    ids, y = synthetic
    for part in make_splits(ids, y, config).values():
        assert part.is_monotonic_increasing   # sentetik ID'ler artan sırada üretildi


def test_check_no_overlap_detects_leak(synthetic, config):
    ids, y = synthetic
    splits = make_splits(ids, y, config)
    splits["test"] = pd.concat([splits["test"], splits["fit"].iloc[:1]], ignore_index=True)
    with pytest.raises(ValueError):
        check_no_overlap(splits, ids)


def test_select_returns_matching_rows(synthetic, config):
    ids, y = synthetic
    X = pd.DataFrame({"a": np.arange(len(ids))})
    splits = make_splits(ids, y, config)
    s_ids, s_X, s_y = select(ids, X, y, splits["val"])
    assert s_ids.tolist() == splits["val"].tolist()
    assert len(s_X) == len(s_y) == len(splits["val"])


@pytest.mark.skipif(not (splits_dir(load_config()) / "fit_ids.csv").exists(),
                    reason="Gerçek bölme dosyaları henüz üretilmedi")
def test_saved_real_splits_no_overlap(config):
    splits = load_splits(config)
    all_ids = pd.concat(list(splits.values()), ignore_index=True)
    assert all_ids.is_unique
    assert len(all_ids) == 307_511
