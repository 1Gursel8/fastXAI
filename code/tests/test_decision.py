import numpy as np
import pytest

from app.config import load_config
from app.models.decision import (
    ACCEPTED,
    REJECTED,
    decide,
    decision_metrics,
    load_threshold,
    save_threshold,
    select_threshold,
    youden_threshold,
)


@pytest.fixture
def config(tmp_path):
    cfg = load_config()
    cfg.paths.artifacts_dir = str(tmp_path)        # testler gerçek artifacts'a yazmasın
    (tmp_path / "model").mkdir()
    return cfg


def test_youden_on_perfectly_separable_data():
    y = np.array([0, 0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.3, 0.7, 0.9])
    t = youden_threshold(y, p)
    # Kusursuz ayrımda eşik pozitiflerin en düşüğüne oturur: TPR=1, FPR=0
    assert t == pytest.approx(0.7)
    m = decision_metrics(y, p, t)
    assert m["tpr_recall"] == 1.0 and m["fpr"] == 0.0


def test_youden_maximizes_j():
    rng = np.random.default_rng(0)
    y = (rng.random(5000) < 0.08).astype(int)
    p = np.clip(0.08 + 0.1 * y + rng.normal(0, 0.05, 5000), 0, 1)
    t = youden_threshold(y, p)
    best = decision_metrics(y, p, t)
    j_best = best["tpr_recall"] - best["fpr"]
    for other in np.linspace(0.01, 0.5, 50):
        m = decision_metrics(y, p, other)
        assert m["tpr_recall"] - m["fpr"] <= j_best + 1e-3


def test_fixed_method(config):
    config.decision.threshold_method = "fixed"
    config.decision.fixed_threshold = 0.3
    assert select_threshold(np.array([0, 1]), np.array([0.1, 0.9]), config) == 0.3


def test_unknown_method_raises(config):
    config.decision.threshold_method = "magic"
    with pytest.raises(ValueError):
        select_threshold(np.array([0, 1]), np.array([0.1, 0.9]), config)


def test_decide_boundary_is_rejected():
    out = decide(np.array([0.09, 0.10, 0.11]), 0.10)
    assert out.tolist() == [ACCEPTED, REJECTED, REJECTED]


def test_threshold_tied_to_model_version(config):
    save_threshold(config, 0.12, "abc123", {})
    assert load_threshold(config, "abc123") == 0.12
    with pytest.raises(ValueError):
        load_threshold(config, "other")


def test_logit_matches_definition():
    from app.models.decision import logit
    assert logit(np.array([0.5]))[0] == pytest.approx(0.0)
    assert logit(np.array([0.078]))[0] == pytest.approx(np.log(0.078 / 0.922))


def test_boundary_distance_symmetric_in_logodds():
    # Olasılıkta asimetrik iki nokta, log-odds'ta eşiğe eşit uzaklıkta olabilir
    from app.models.decision import boundary_distance, logit
    t = 0.078
    lo = 1 / (1 + np.exp(-(float(logit(t)) - 0.5)))
    hi = 1 / (1 + np.exp(-(float(logit(t)) + 0.5)))
    d = boundary_distance(np.array([lo, hi]), t)
    assert d[0] == pytest.approx(0.5) and d[1] == pytest.approx(0.5)
    assert (t - lo) < (hi - t)       # olasılıkta alt taraf daha dar


def test_band_delta_target_share(config):
    from app.models.decision import is_near_boundary, select_band_delta
    config.decision.band_method = "target_share"
    config.decision.band_target_share = 0.10
    rng = np.random.default_rng(0)
    p = np.clip(rng.beta(1, 12, 20000), 1e-6, 1 - 1e-6)
    delta = select_band_delta(p, 0.078, config)
    assert is_near_boundary(p, 0.078, delta).mean() == pytest.approx(0.10, abs=0.005)


def test_band_fixed_delta(config):
    from app.models.decision import select_band_delta
    config.decision.band_method = "fixed_delta"
    config.decision.band_fixed_delta = 0.3
    assert select_band_delta(np.array([0.1]), 0.078, config) == 0.3
