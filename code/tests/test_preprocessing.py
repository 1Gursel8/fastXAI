import numpy as np
import pandas as pd
import pytest

from app.pipeline.preprocessing import Preprocessor


@pytest.fixture
def X_fit():
    return pd.DataFrame({
        "AMT_INCOME": [100.0, np.nan, 300.0, 400.0],
        "FLAG_OWN_CAR": [1, 0, 0, 1],
        "CODE_GENDER": ["F", "M", "F", "MISSING"],
        "NAME_TYPE_SUITE": ["Family", np.nan, "Spouse, partner", "Family"],
    })


@pytest.fixture
def X_other():
    # test kümesini taklit eder: X_fit'te OLMAYAN bir kategori ("Children") içerir
    return pd.DataFrame({
        "AMT_INCOME": [np.nan, 250.0],
        "FLAG_OWN_CAR": [0, 1],
        "CODE_GENDER": ["M", "F"],
        "NAME_TYPE_SUITE": ["Children", np.nan],
    })


def test_preprocessing_no_leakage(X_fit, X_other):
    # Kategoriler yalnızca X_fit'ten öğrenilir; diğer kümedeki yeni kategori sütun yaratmaz
    pre = Preprocessor("MISSING").fit(X_fit)
    assert "NAME_TYPE_SUITE__Children" not in pre.output_columns
    out = pre.transform(X_other)
    assert list(out.columns) == pre.output_columns
    suite_cols = [c for c in out.columns if c.startswith("NAME_TYPE_SUITE__")]
    assert out.loc[0, suite_cols].sum() == 0          # görülmemiş → hepsi 0
    assert pre.unseen_category_counts(X_other) == {"NAME_TYPE_SUITE": 1}


def test_fit_on_other_data_does_not_change_fitted_state(X_fit, X_other):
    pre = Preprocessor("MISSING").fit(X_fit)
    before = pre.to_dict()
    pre.transform(X_other)
    assert pre.to_dict() == before


def test_numeric_nan_preserved(X_fit, X_other):
    # K9 — sayısal NaN doldurulmaz
    pre = Preprocessor("MISSING").fit(X_fit)
    assert np.isnan(pre.transform(X_fit).loc[1, "AMT_INCOME"])
    assert np.isnan(pre.transform(X_other).loc[0, "AMT_INCOME"])


def test_categorical_nan_becomes_missing(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    out = pre.transform(X_fit)
    assert out.loc[1, "NAME_TYPE_SUITE__MISSING"] == 1.0
    # MISSING kategorisi tek sütunda toplanır (adım 1'deki XNA → MISSING ile aynı)
    assert out.loc[3, "CODE_GENDER__MISSING"] == 1.0


def test_onehot_rows_sum_to_one_for_seen_categories(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    out = pre.transform(X_fit)
    for col in pre.categories:
        cols = [c for c in out.columns if c.startswith(col + "__")]
        assert (out[cols].sum(axis=1) == 1).all()


def test_output_is_float32_and_numeric(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    out = pre.transform(X_fit)
    assert (out.dtypes == np.float32).all()


def test_safe_column_names(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    assert "NAME_TYPE_SUITE__Spouse_partner" in pre.output_columns
    for c in pre.output_columns:
        assert not any(ch in c for ch in "[]<, /")


def test_column_order_independent_of_input_order(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    shuffled = X_fit[X_fit.columns[::-1]]
    pd.testing.assert_frame_equal(pre.transform(X_fit), pre.transform(shuffled))


def test_save_load_roundtrip(X_fit, X_other, tmp_path):
    pre = Preprocessor("MISSING").fit(X_fit)
    path = tmp_path / "pre.json"
    pre.save(path)
    loaded = Preprocessor.load(path)
    pd.testing.assert_frame_equal(pre.transform(X_other), loaded.transform(X_other))


def test_missing_input_column_raises(X_fit):
    pre = Preprocessor("MISSING").fit(X_fit)
    with pytest.raises(ValueError):
        pre.transform(X_fit.drop(columns=["CODE_GENDER"]))
