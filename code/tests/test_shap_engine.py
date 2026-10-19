import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.models.xgboost_model import XGBModel
from app.tasks.shap_engine import ShapEngine, top_k


@pytest.fixture(scope="module")
def model_and_data():
    cfg = load_config()
    cfg.model.n_estimators = 30
    rng = np.random.default_rng(0)
    n = 3000
    X = pd.DataFrame({
        "a": rng.normal(size=n), "b": rng.normal(size=n), "c": rng.integers(0, 2, n),
    }).astype(np.float32)
    X.loc[rng.random(n) < 0.3, "b"] = np.nan
    logit = 1.5 * X["a"] - X["c"] + np.where(X["b"].isna(), 0.8, 0.3 * X["b"].fillna(0))
    y = pd.Series((rng.random(n) < 1 / (1 + np.exp(-logit))).astype(np.int8))
    return XGBModel.train(X, y, cfg), X


def test_batch_shap_equals_individual(model_and_data):
    # spec §10 — toplu ve tekil SHAP aynı sonucu vermeli
    model, X = model_and_data
    engine = ShapEngine(model)
    batch = engine.explain(X.iloc[:50])
    single = np.vstack([engine.explain_one(X.iloc[[i]]) for i in range(50)])
    np.testing.assert_allclose(batch, single, atol=1e-6)


def test_local_accuracy(model_and_data):
    # base + Σ shap = log-odds(p)
    model, X = model_and_data
    engine = ShapEngine(model)
    assert engine.local_accuracy_error(X.iloc[:500]) < 1e-4
    p = model.predict_proba(X.iloc[:500])
    logit = engine.base_value + engine.explain(X.iloc[:500]).sum(axis=1)
    np.testing.assert_allclose(1 / (1 + np.exp(-logit)), p, atol=1e-4)


def test_backends_agree(model_and_data):
    model, X = model_and_data
    native = ShapEngine(model, "xgboost_native").explain(X.iloc[:300])
    lib = ShapEngine(model, "shap").explain(X.iloc[:300])
    np.testing.assert_allclose(native, lib, atol=1e-5)


def test_nan_rows_explained(model_and_data):
    model, X = model_and_data
    engine = ShapEngine(model)
    nan_rows = X[X["b"].isna()].iloc[:20]
    values = engine.explain(nan_rows)
    assert values.shape == (20, 3)
    assert np.isfinite(values).all()


def test_output_shape_dtype_and_numpy_input(model_and_data):
    model, X = model_and_data
    engine = ShapEngine(model)
    v = engine.explain(X.iloc[:10].to_numpy())
    assert v.shape == (10, 3) and v.dtype == np.float32
    assert engine.explain_one(X.iloc[0].to_numpy()).shape == (3,)


def test_wrong_input_raises(model_and_data):
    model, X = model_and_data
    engine = ShapEngine(model)
    with pytest.raises(ValueError):
        engine.explain(X[["b", "a", "c"]])
    with pytest.raises(ValueError):
        engine.explain(np.zeros((1, 5), dtype=np.float32))


def test_unknown_backend_raises(model_and_data):
    model, _ = model_and_data
    with pytest.raises(ValueError):
        ShapEngine(model, "magic")


def test_top_k_orders_by_absolute_contribution():
    out = top_k(np.array([0.1, -0.5, 0.3]), ["x", "y", "z"], k=2)
    assert [o["feature"] for o in out] == ["y", "z"]
    assert out[0]["contribution"] == -0.5
