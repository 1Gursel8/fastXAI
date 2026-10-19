import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.pipeline.data_loading import (
    ANOMALY_FLAG_COLUMN,
    clean_deterministic,
    split_id_target,
)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def raw():
    return pd.DataFrame({
        "SK_ID_CURR": [1, 2, 3, 4],
        "TARGET": [0, 1, 0, 0],
        "DAYS_EMPLOYED": [-100, 365243, -5000, 365243],
        "CODE_GENDER": ["F", "M", "XNA", "F"],
        "ORGANIZATION_TYPE": ["XNA", "Bank", "XNA", "Other"],
        "FLAG_OWN_CAR": ["Y", "N", "N", "Y"],
        "FLAG_OWN_REALTY": ["N", "N", "Y", "Y"],
        "OCCUPATION_TYPE": ["Laborers", np.nan, "Core staff", np.nan],
    })


def test_days_employed_anomaly(raw, config):
    out = clean_deterministic(raw, config)
    assert out["DAYS_EMPLOYED"].isna().tolist() == [False, True, False, True]
    assert out[ANOMALY_FLAG_COLUMN].tolist() == [0, 1, 0, 1]


def test_invalid_categories_replaced(raw, config):
    out = clean_deterministic(raw, config)
    assert "XNA" not in out["CODE_GENDER"].values
    assert out["CODE_GENDER"].tolist() == ["F", "M", "MISSING", "F"]
    assert out["ORGANIZATION_TYPE"].tolist() == ["MISSING", "Bank", "MISSING", "Other"]


def test_yes_no_mapped(raw, config):
    out = clean_deterministic(raw, config)
    assert out["FLAG_OWN_CAR"].tolist() == [1, 0, 0, 1]
    assert out["FLAG_OWN_REALTY"].tolist() == [0, 0, 1, 1]


def test_real_missing_left_for_step3(raw, config):
    # Gerçek NaN'lar bu adımda doldurulmaz — doldurma istatistiği X_fit'ten gelmeli (adım 3)
    out = clean_deterministic(raw, config)
    assert out["OCCUPATION_TYPE"].isna().sum() == 2


def test_input_not_mutated_and_no_rows_dropped(raw, config):
    before = raw.copy()
    out = clean_deterministic(raw, config)
    pd.testing.assert_frame_equal(raw, before)
    assert len(out) == len(raw)


def test_split_id_target(raw, config):
    ids, X, y = split_id_target(clean_deterministic(raw, config), config)
    assert "SK_ID_CURR" not in X.columns and "TARGET" not in X.columns
    assert ids.tolist() == [1, 2, 3, 4]
    assert y.tolist() == [0, 1, 0, 0]


def test_unexpected_yes_no_value_raises(raw, config):
    raw.loc[0, "FLAG_OWN_CAR"] = "maybe"
    with pytest.raises(ValueError):
        clean_deterministic(raw, config)
