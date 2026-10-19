import math

import pytest

from app.config import load_config


def test_config_loads_and_paths_resolve():
    config = load_config()
    assert config.model.random_state == 42
    assert config.path("dataset").name == "application_train.csv"
    assert config.path("dataset").exists()


def test_threshold_scaling():
    config = load_config()
    config.kdtree.dual_threshold = False
    config.kdtree.threshold_normalized = 0.15
    for d in (5, 10, 20):
        expected = (0.15 * math.sqrt(d)) ** 2
        assert math.isclose(config.threshold_squared("accept", d), expected)
        assert math.isclose(config.threshold_squared("reject", d), expected)


def test_dual_threshold_independent():
    config = load_config()
    config.kdtree.dual_threshold = True
    config.kdtree.threshold_normalized_accept = 0.10
    config.kdtree.threshold_normalized_reject = 0.20
    d = 10
    assert math.isclose(config.threshold_squared("accept", d), (0.10 * math.sqrt(d)) ** 2)
    assert math.isclose(config.threshold_squared("reject", d), (0.20 * math.sqrt(d)) ** 2)


def test_threshold_below_sentinel_gap_enforced():
    # K9 — threshold_real >= 1 ise eksik/dolu eşleşebilir → hata
    config = load_config()
    config.kdtree.dual_threshold = False
    config.kdtree.threshold_normalized = 0.30
    config.threshold_squared("accept", 10)        # 0.30·√10 ≈ 0.95 < 1 → geçer
    with pytest.raises(ValueError):
        config.threshold_squared("accept", 12)    # 0.30·√12 ≈ 1.04 ≥ 1 → hata
