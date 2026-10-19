"""Adım 4 — XGBoost model yönetimi.

Model YALNIZCA X_fit üzerinde, ham (ölçeklenmemiş, NaN'ları korunmuş) X_model ile eğitilir
(ILERLEME.md K3, K9). Sınıf ağırlığı verilmez; olasılık kalibrasyonu korunur, sınıf dengesizliği
adım 5'teki karar eşiğiyle yönetilir (K4).

model_version: kaydedilen model dosyasının SHA-256 özetinin ilk 12 karakteri. Her centroid
SHAP kaydı ve Celery mesajı bu sürümü taşır (spec §4, cache.store_model_version).
"""
import hashlib
import json
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import roc_auc_score

from app.config import Config, load_config

log = logging.getLogger(__name__)

MODEL_FILE = "xgb_model.json"
META_FILE = "model_meta.json"
VERSION_LENGTH = 12


class XGBModel:
    def __init__(self, booster: xgb.XGBClassifier, version: str | None = None):
        self.model = booster
        self.version = version

    @property
    def feature_names(self) -> list[str]:
        return list(self.model.get_booster().feature_names)

    @classmethod
    def train(cls, X_fit: pd.DataFrame, y_fit: pd.Series, config: Config) -> "XGBModel":
        m = config.model
        clf = xgb.XGBClassifier(
            max_depth=m.max_depth,
            n_estimators=m.n_estimators,
            learning_rate=m.learning_rate,
            tree_method=m.tree_method,
            subsample=m.subsample,
            colsample_bytree=m.colsample_bytree,
            random_state=m.random_state,
            objective="binary:logistic",
            eval_metric="auc",
        )
        clf.fit(X_fit, y_fit)
        return cls(clf)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """P(temerrüt) — TARGET=1 olasılığı."""
        if list(X.columns) != self.feature_names:
            raise ValueError("Girdi sütunları modelin eğitildiği sütunlarla aynı sırada değil")
        return self.model.predict_proba(X)[:, 1]

    def save(self, model_dir: Path, meta: dict | None = None) -> str:
        model_dir.mkdir(parents=True, exist_ok=True)
        path = model_dir / MODEL_FILE
        self.model.save_model(path)
        self.version = file_version(path)
        meta = {**(meta or {}), "model_version": self.version, "n_features": len(self.feature_names)}
        (model_dir / META_FILE).write_text(json.dumps(meta, indent=2, ensure_ascii=False),
                                           encoding="utf-8")
        return self.version

    @classmethod
    def load(cls, model_dir: Path) -> "XGBModel":
        path = model_dir / MODEL_FILE
        clf = xgb.XGBClassifier()
        clf.load_model(path)
        return cls(clf, version=file_version(path))


def file_version(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:VERSION_LENGTH]


def model_dir(config: Config) -> Path:
    return config.path("artifacts_dir") / "model"


def measure_latency(model: XGBModel, X: pd.DataFrame, n_single: int = 200) -> dict:
    """Tek satır ve toplu tahmin süreleri — kararın 'anında' üretilebildiğinin kanıtı."""
    single = []
    for i in range(n_single):
        row = X.iloc[[i]]
        t0 = time.perf_counter()
        model.predict_proba(row)
        single.append(time.perf_counter() - t0)
    t0 = time.perf_counter()
    model.predict_proba(X)
    batch = time.perf_counter() - t0
    p50, p95, p99 = np.percentile(np.array(single) * 1e3, [50, 95, 99])
    return {
        "single_row_ms": {"p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3)},
        "batch_rows": len(X),
        "batch_total_s": round(batch, 3),
        "batch_per_row_us": round(batch / len(X) * 1e6, 2),
    }


if __name__ == "__main__":
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    _, X_fit, y_fit = matrices["fit"]

    log.info("XGBoost eğitimi başlıyor: X_fit=%s", X_fit.shape)
    t0 = time.perf_counter()
    model = XGBModel.train(X_fit, y_fit, config)
    train_seconds = time.perf_counter() - t0
    log.info("Eğitim tamamlandı: %.1f s", train_seconds)

    auc = {name: round(float(roc_auc_score(y, model.predict_proba(X))), 4)
           for name, (_, X, y) in matrices.items()}
    for name, value in auc.items():
        log.info("AUC %-14s %.4f", name, value)

    gain = model.model.get_booster().get_score(importance_type="gain")
    top_gain = dict(sorted(gain.items(), key=lambda kv: kv[1], reverse=True)[:15])
    latency = measure_latency(model, matrices["test"][1])
    log.info("Tek satır tahmin p50=%.3f ms, p99=%.3f ms",
             latency["single_row_ms"]["p50"], latency["single_row_ms"]["p99"])

    meta = {
        "trained_on": "fit",
        "n_train_rows": len(X_fit),
        "params": config.model.to_dict(),
        "train_seconds": round(train_seconds, 1),
        "auc": auc,
        "min_auc": config.model.min_auc,
        "passes_min_auc": auc["test"] >= config.model.min_auc,
        "n_features_used": len(gain),
        "top15_gain": {k: round(v, 2) for k, v in top_gain.items()},
        "latency": latency,
    }
    version = model.save(model_dir(config), meta)
    log.info("Model kaydedildi: model_version=%s", version)
    if not meta["passes_min_auc"]:
        raise SystemExit(f"Test AUC {auc['test']} < {config.model.min_auc}")
