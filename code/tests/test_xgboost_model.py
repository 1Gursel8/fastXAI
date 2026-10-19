import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.models.xgboost_model import XGBModel, file_version


@pytest.fixture
def config():
    cfg = load_config()
    cfg.model.n_estimators = 20     # testler hızlı olsun
    return cfg


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    n = 2000
    X = pd.DataFrame({
        "a": rng.normal(size=n).astype(np.float32),
        "b": rng.normal(size=n).astype(np.float32),
        "c": rng.integers(0, 2, size=n).astype(np.float32),
    })
    X.loc[rng.random(n) < 0.3, "b"] = np.nan          # NaN'lı sütun (K9)
    logit = 1.5 * X["a"] - 1.0 * X["c"] + np.where(X["b"].isna(), 0.8, 0.0)
    y = pd.Series((rng.random(n) < 1 / (1 + np.exp(-logit))).astype(np.int8))
    return X, y


def test_trains_with_nan_and_predicts_probabilities(data, config):
    X, y = data
    model = XGBModel.train(X, y, config)
    p = model.predict_proba(X)
    assert p.shape == (len(X),)
    assert ((p >= 0) & (p <= 1)).all()


def test_save_load_roundtrip_same_predictions_and_version(data, config, tmp_path):
    X, y = data
    model = XGBModel.train(X, y, config)
    version = model.save(tmp_path, {"note": "test"})
    loaded = XGBModel.load(tmp_path)
    np.testing.assert_allclose(model.predict_proba(X), loaded.predict_proba(X), rtol=1e-6)
    assert loaded.version == version
    assert len(version) == 12


def test_model_version_changes_when_model_changes(data, config, tmp_path):
    X, y = data
    v1 = XGBModel.train(X, y, config).save(tmp_path / "m1")
    config.model.n_estimators = 21
    v2 = XGBModel.train(X, y, config).save(tmp_path / "m2")
    assert v1 != v2


def test_training_is_deterministic(data, config, tmp_path):
    X, y = data
    v1 = XGBModel.train(X, y, config).save(tmp_path / "m1")
    v2 = XGBModel.train(X, y, config).save(tmp_path / "m2")
    assert v1 == v2


def test_wrong_column_order_raises(data, config):
    X, y = data
    model = XGBModel.train(X, y, config)
    with pytest.raises(ValueError):
        model.predict_proba(X[["b", "a", "c"]])


def test_file_version_is_content_hash(tmp_path):
    p = tmp_path / "f.json"
    p.write_text("abc")
    v1 = file_version(p)
    p.write_text("abd")
    assert v1 != file_version(p)
