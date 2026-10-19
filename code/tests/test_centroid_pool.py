import json

import numpy as np
import pandas as pd
import pytest

from app.config import load_config
from app.pipeline.splitting import load_splits, splits_dir


class FakeModel:
    """Kararı yalnızca 'p' sütunundan veren model (gerçek etiketten bağımsız)."""
    def predict_proba(self, X):
        return X["p"].to_numpy()


def test_pool_expansion_uses_model_decision_not_label():
    # K5 — havuzdan seçim modelin kararına göre; gerçek etiket hiçbir rol oynamaz
    from app.core.index_builder import pool_rejects
    X_pool = pd.DataFrame({"p": [0.9, 0.01, 0.5, 0.02]})
    y_pool = pd.Series([0, 1, 0, 1])          # gerçek etiket kararın TERSİ: kullanılırsa test düşer
    XI = np.arange(8, dtype=np.float32).reshape(4, 2)
    matrices = {"centroid_pool": (None, X_pool, y_pool)}
    PI, PM = pool_rejects(matrices, FakeModel(), threshold=0.1, X_index={"centroid_pool": XI})
    np.testing.assert_array_equal(PI, XI[[0, 2]])                     # p ≥ 0,1 olanlar
    np.testing.assert_array_equal(PM[:, 0], np.array([0.9, 0.5], dtype=np.float32))   # X_model float32


@pytest.mark.skipif(not (splits_dir(load_config()) / "fit_ids.csv").exists(),
                    reason="Gerçek bölme dosyaları yok")
def test_centroid_pool_not_in_training():
    # spec §10 — havuz kayıtları fit() çağrısına hiç girmez: model YALNIZCA fit kümesiyle eğitildi
    config = load_config()
    splits = load_splits(config)
    assert not set(splits["centroid_pool"]) & set(splits["fit"])
    meta_path = config.path("artifacts_dir") / "model" / "model_meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        assert meta["trained_on"] == "fit"
        assert meta["n_train_rows"] == len(splits["fit"])
    assert not set(splits["centroid_pool"]) & set(splits["test"])   # havuz test'ten ayrık (spec §1.1)
