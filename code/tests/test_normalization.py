import math

import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.pipeline.normalization import IndexScaler, load_scaler, save_scaler


@pytest.fixture
def config(tmp_path):
    cfg = load_config()
    cfg.paths.artifacts_dir = str(tmp_path)
    return cfg


@pytest.fixture
def X_fit():
    rng = np.random.default_rng(0)
    n = 10_000
    income = rng.lognormal(10, 1, n)
    income[:5] = 1e9                                     # uç değerler
    days = -rng.uniform(0, 20000, n)
    days[rng.random(n) < 0.2] = np.nan                   # %20 eksik
    return pd.DataFrame({"income": income, "days": days,
                         "flag": (rng.random(n) < 0.4).astype(np.float32)})


FEATURES = ["income", "days", "flag"]


def test_bounds_from_fit_only_no_leakage(X_fit, config):
    # spec §10 test_preprocessing_no_leakage'in KD-Tree karşılığı: sınırlar yalnızca X_fit'ten
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    before = scaler.to_dict()
    X_other = X_fit * 10                                 # tamamen farklı dağılım
    scaler.transform(X_other)
    assert scaler.to_dict() == before
    assert scaler.lower["income"] == pytest.approx(np.nanpercentile(X_fit["income"], 1))
    assert scaler.upper["income"] == pytest.approx(np.nanpercentile(X_fit["income"], 99))


def test_output_range_dtype_and_layout(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    X_index = scaler.transform(X_fit)
    assert X_index.dtype == np.float32 and X_index.flags["C_CONTIGUOUS"]
    assert X_index.shape == (len(X_fit), 3)
    valid = (X_index == -1.0) | ((X_index >= 0) & (X_index <= 1))
    assert valid.all()


def test_outliers_clipped(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    X_index = scaler.transform(X_fit)
    assert (X_index[:5, 0] == 1.0).all()                 # 1e9 → üst sınıra kırpıldı
    stats = scaler.clip_stats(X_fit)["income"]
    assert stats["clipped_high"] == pytest.approx(0.01, abs=0.002)
    assert stats["clipped_low"] == pytest.approx(0.01, abs=0.002)


def test_missing_becomes_sentinel(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    X_index = scaler.transform(X_fit)
    nan = X_fit["days"].isna().to_numpy()
    assert (X_index[nan, 1] == -1.0).all()
    assert (X_index[~nan, 1] >= 0).all()


def test_missing_and_present_never_within_threshold(X_fit, config):
    # K9 — eksik ve dolu iki başvuru, izin verilen en büyük eşikte bile eşleşemez
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    a = X_fit.iloc[[0]].copy()
    b = a.copy()
    b["days"] = np.nan
    if np.isnan(a["days"].iloc[0]):
        a["days"] = -5000.0
    va, vb = scaler.transform(a)[0], scaler.transform(b)[0]
    dist_squared = float(((va - vb) ** 2).sum())
    d = scaler.d
    t_max = config.normalization.sentinel_gap / math.sqrt(d) - 1e-9
    config.kdtree.threshold_normalized = t_max
    assert dist_squared >= 1.0 > config.threshold_squared("accept", d)


def test_binary_exempt(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    X_index = scaler.transform(X_fit)
    np.testing.assert_array_equal(X_index[:, 2], X_fit["flag"].to_numpy(np.float32))
    assert scaler.binary["flag"] and not scaler.binary["income"]


def test_constant_feature_raises(config):
    X = pd.DataFrame({"c": np.full(100, 5.0)})
    with pytest.raises(ValueError):
        IndexScaler.from_config(config).fit(X, ["c"])


def test_save_load_roundtrip_and_model_version(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    save_scaler(scaler, config, "abc123")
    loaded = load_scaler(config, "abc123")
    np.testing.assert_array_equal(scaler.transform(X_fit), loaded.transform(X_fit))
    with pytest.raises(ValueError):
        load_scaler(config, "other")


def test_single_row_matches_batch(X_fit, config):
    # API tek başvuruyu dönüştürecek; toplu dönüşümle aynı sonuç vermeli
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    batch = scaler.transform(X_fit.iloc[:50])
    single = np.vstack([scaler.transform(X_fit.iloc[[i]]) for i in range(50)])
    np.testing.assert_array_equal(batch, single)


def test_missing_input_column_raises(X_fit, config):
    scaler = IndexScaler.from_config(config).fit(X_fit, FEATURES)
    with pytest.raises(ValueError):
        scaler.transform(X_fit.drop(columns=["days"]))
