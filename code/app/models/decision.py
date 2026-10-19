"""Adım 5 — Onay/red karar eşiği (ILERLEME.md K4).

Model P(temerrüt) üretir; p >= decision_threshold → REJECTED, aksi halde ACCEPTED.
Eşik YALNIZCA X_val üzerinde seçilir (fit'te seçilirse ezber nedeniyle yanıltıcı olur,
test'te seçilirse test bilgisi sızar).

Eşik belirli bir model sürümüne aittir: model yeniden eğitilirse eşik de yeniden seçilmelidir.
Bu nedenle kayıt model_version taşır ve yüklemede doğrulanır.
"""
import json
import logging

import numpy as np
from sklearn.metrics import confusion_matrix, roc_curve

from app.config import Config, load_config

log = logging.getLogger(__name__)

ACCEPTED = "ACCEPTED"
REJECTED = "REJECTED"
THRESHOLD_FILE = "decision_threshold.json"


def youden_threshold(y_true: np.ndarray, p: np.ndarray) -> float:
    """ROC eğrisinde TPR − FPR'yi en büyük yapan eşik."""
    fpr, tpr, thresholds = roc_curve(y_true, p)
    # roc_curve'ün ilk eşiği +inf'tir (hiç kimse pozitif değil); dışarıda bırakılır
    j = tpr[1:] - fpr[1:]
    return float(thresholds[1:][int(np.argmax(j))])


def select_threshold(y_val: np.ndarray, p_val: np.ndarray, config: Config) -> float:
    method = config.decision.threshold_method
    if method == "youden":
        return youden_threshold(y_val, p_val)
    if method == "fixed":
        return float(config.decision.fixed_threshold)
    raise ValueError(f"Bilinmeyen threshold_method: {method}")


def decide(p: np.ndarray, threshold: float) -> np.ndarray:
    """Olasılıktan karar: p >= eşik → REJECTED."""
    return np.where(np.asarray(p) >= threshold, REJECTED, ACCEPTED)


def logit(p: np.ndarray) -> np.ndarray:
    """Olasılık → log-odds. XGBoost'un ve TreeSHAP'ın kendi çıktı ölçeği."""
    p = np.clip(np.asarray(p, dtype=np.float64), 1e-12, 1 - 1e-12)
    return np.log(p / (1 - p))


def boundary_distance(p: np.ndarray, threshold: float) -> np.ndarray:
    """Karar sınırına log-odds uzaklığı: kararı çevirmek için SHAP toplamının kayması gereken miktar."""
    return np.abs(logit(p) - logit(threshold))


def select_band_delta(p_val: np.ndarray, threshold: float, config: Config) -> float:
    d = config.decision
    if d.band_method == "target_share":
        return float(np.quantile(boundary_distance(p_val, threshold), d.band_target_share))
    if d.band_method == "fixed_delta":
        return float(d.band_fixed_delta)
    raise ValueError(f"Bilinmeyen band_method: {d.band_method}")


def is_near_boundary(p: np.ndarray, threshold: float, delta: float) -> np.ndarray:
    return boundary_distance(p, threshold) < delta


def decision_metrics(y_true: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    """Pozitif sınıf = temerrüt = REJECTED."""
    rejected = (np.asarray(p) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, rejected, labels=[0, 1]).ravel()
    n = len(y_true)
    return {
        "n": int(n),
        "n_accepted": int(tn + fn),
        "n_rejected": int(tp + fp),
        "reject_rate": round((tp + fp) / n, 4),
        "tpr_recall": round(tp / (tp + fn), 4),          # temerrüde düşenlerin yakalanan oranı
        "fpr": round(fp / (fp + tn), 4),                 # ödeyenlerin yanlışlıkla reddedilen oranı
        "precision": round(tp / (tp + fp), 4) if tp + fp else 0.0,
        "default_rate_accepted": round(fn / (tn + fn), 4) if tn + fn else 0.0,
        "default_rate_rejected": round(tp / (tp + fp), 4) if tp + fp else 0.0,
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def threshold_path(config: Config):
    return config.path("artifacts_dir") / "model" / THRESHOLD_FILE


def save_threshold(config: Config, threshold: float, model_version: str, extra: dict) -> None:
    record = {"decision_threshold": threshold,
              "method": config.decision.threshold_method,
              "model_version": model_version, **extra}
    threshold_path(config).write_text(json.dumps(record, indent=2, ensure_ascii=False),
                                      encoding="utf-8")


def load_record(config: Config, model_version: str) -> dict:
    record = json.loads(threshold_path(config).read_text(encoding="utf-8"))
    if record["model_version"] != model_version:
        raise ValueError(
            f"Eşik model {record['model_version']} için seçilmiş, yüklü model {model_version}. "
            "Adım 5'i yeniden çalıştırın.")
    return record


def load_threshold(config: Config, model_version: str) -> float:
    return float(load_record(config, model_version)["decision_threshold"])


if __name__ == "__main__":
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))

    probs = {name: model.predict_proba(X) for name, (_, X, _) in matrices.items()}
    y = {name: v[2].to_numpy() for name, v in matrices.items()}

    threshold = select_threshold(y["val"], probs["val"], config)
    log.info("Karar eşiği (%s, val): %.4f", config.decision.threshold_method, threshold)

    metrics = {name: decision_metrics(y[name], probs[name], threshold) for name in matrices}
    for name, m in metrics.items():
        log.info("%-14s red oranı=%.4f  TPR=%.4f  FPR=%.4f  kabul edilenlerde temerrüt=%.4f",
                 name, m["reject_rate"], m["tpr_recall"], m["fpr"], m["default_rate_accepted"])

    # Hipotez testi (adım 9) için "karar sınırına yakın" bandı — log-odds ölçeğinde, val'den
    delta = select_band_delta(probs["val"], threshold, config)
    p_test = probs["test"]
    near = is_near_boundary(p_test, threshold, delta)
    t_logit = float(logit(threshold))
    band_prob = [float(1 / (1 + np.exp(-(t_logit - delta)))),
                 float(1 / (1 + np.exp(-(t_logit + delta))))]
    log.info("Sınır bandı: log-odds delta=%.4f → olasılık aralığı [%.4f, %.4f]", delta, *band_prob)

    extra = {
        "selected_on": "val",
        "metrics": metrics,
        "tree_sizes_fit": {"accept": metrics["fit"]["n_accepted"],
                           "reject": metrics["fit"]["n_rejected"]},
        "centroid_pool_rejected": metrics["centroid_pool"]["n_rejected"],
        "test_probability_quantiles": {
            str(q): round(float(np.quantile(p_test, q)), 4)
            for q in (0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99)},
        "threshold_logodds": round(t_logit, 4),
        "band": {
            "scale": "logodds",
            "method": config.decision.band_method,
            "delta": round(delta, 4),
            "probability_range": [round(b, 4) for b in band_prob],
            "val_share": round(float(is_near_boundary(probs["val"], threshold, delta).mean()), 4),
            "test_share": round(float(near.mean()), 4),
            "test_share_by_decision": {
                ACCEPTED: round(float(near[p_test < threshold].mean()), 4),
                REJECTED: round(float(near[p_test >= threshold].mean()), 4),
            },
        },
    }
    save_threshold(config, threshold, model.version, extra)
    log.info("fit içinde ağaç büyüklükleri: accept=%d reject=%d",
             extra["tree_sizes_fit"]["accept"], extra["tree_sizes_fit"]["reject"])
    log.info("Test kümesinde sınıra yakın oran: %.4f", extra["band"]["test_share"])
    log.info("Kaydedildi: %s", threshold_path(config))
