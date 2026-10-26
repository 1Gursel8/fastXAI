"""Adım 8 — KD-Tree için öznitelik uzayı: X_index.

YALNIZCA adım 7'de seçilen sütunlar ve YALNIZCA KD-Tree mesafe hesabı için (K3):
  1. Sürekli sütun: Min-Max, sınırlar X_fit'in 1. ve 99. yüzdeliği (NaN'lar hesaba katılmaz)
  2. Sınır dışı değerler [0, 1]'e kırpılır (clipping) — uç değerler çözünürlüğü bozmasın
  3. İkili sütun: dönüşümden muaf (zaten 0/1)
  4. NaN → missing_sentinel (−1). Dolu değerler [0, 1]'de olduğundan eksik↔dolu eksen
     mesafesi ≥ 1 > threshold_real (K9) → eksik ve dolu başvurular asla eşleşmez.

Sınırlar yalnızca X_fit'ten hesaplanır, diske yazılır; val/test/çalışma anında yeniden
hesaplanmaz (spec §1.3, veri sızıntısı önlemi). Çıktı C-sıralı float32 (spec §3.2).
"""
import json
import logging

import numpy as np
import pandas as pd

from app.config import Config, load_config
from app.pipeline.feature_selection import is_binary

log = logging.getLogger(__name__)

BOUNDS_FILE = "scaler_bounds.json"


class IndexScaler:
    def __init__(self, lower_percentile: float, upper_percentile: float, sentinel: float):
        self.lower_percentile = lower_percentile
        self.upper_percentile = upper_percentile
        self.sentinel = sentinel
        self.features: list[str] = []
        self.binary: dict[str, bool] = {}
        self.lower: dict[str, float] = {}
        self.upper: dict[str, float] = {}

    @classmethod
    def from_config(cls, config: Config) -> "IndexScaler":
        n = config.normalization
        return cls(n.lower_percentile, n.upper_percentile, n.missing_sentinel)

    @property
    def d(self) -> int:
        return len(self.features)

    def fit(self, X_fit: pd.DataFrame, features: list[str], degenerate: str = "error") -> "IndexScaler":
        """degenerate: 1./99. yüzdelik çakışırsa "error" (sistem; varsayılan) ya da "minmax" (adım 22 d = oran kolu:
        o sütunda yüzdelik yerine X_fit'in en küçük / en büyük değeri; verilenKararlarAdim22 D6)."""
        self.features = list(features)
        self.degenerate_columns = []
        for f in self.features:
            col = X_fit[f].to_numpy(np.float64)
            self.binary[f] = is_binary(X_fit[f])
            if self.binary[f]:
                self.lower[f], self.upper[f] = 0.0, 1.0
                continue
            lo, hi = np.nanpercentile(col, [self.lower_percentile, self.upper_percentile])
            if not hi > lo and degenerate == "minmax":
                lo, hi = float(np.nanmin(col)), float(np.nanmax(col))
                self.degenerate_columns.append(f)
            if not hi > lo:
                raise ValueError(f"{f}: yüzdelik sınırları çakışıyor ({lo}, {hi}); sütun KD-Tree için uygun değil")
            self.lower[f], self.upper[f] = float(lo), float(hi)
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        """(n, d) C-sıralı float32 X_index."""
        if not self.features:
            raise RuntimeError("IndexScaler fit edilmedi")
        missing = [f for f in self.features if f not in X.columns]
        if missing:
            raise ValueError(f"Girdide eksik sütunlar: {missing}")
        out = np.empty((len(X), self.d), dtype=np.float32)
        for j, f in enumerate(self.features):
            col = X[f].to_numpy(np.float64)
            nan = np.isnan(col)
            if self.binary[f]:
                scaled = col
            else:
                scaled = np.clip((col - self.lower[f]) / (self.upper[f] - self.lower[f]), 0.0, 1.0)
            out[:, j] = np.where(nan, self.sentinel, scaled)
        return np.ascontiguousarray(out)

    def clip_stats(self, X: pd.DataFrame) -> dict:
        """Her sürekli sütun için alt/üst sınıra kırpılan ve eksik (sentinel) oranları."""
        stats = {}
        for f in self.features:
            col = X[f].to_numpy(np.float64)
            nan = np.isnan(col)
            entry = {"missing": round(float(nan.mean()), 4)}
            if not self.binary[f]:
                entry["clipped_low"] = round(float((col[~nan] < self.lower[f]).sum() / len(col)), 4)
                entry["clipped_high"] = round(float((col[~nan] > self.upper[f]).sum() / len(col)), 4)
            stats[f] = entry
        return stats

    def to_dict(self) -> dict:
        return {
            "features": self.features,
            "lower_percentile": self.lower_percentile,
            "upper_percentile": self.upper_percentile,
            "sentinel": self.sentinel,
            "bounds": {f: {"binary": self.binary[f], "lower": self.lower[f], "upper": self.upper[f]}
                       for f in self.features},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "IndexScaler":
        s = cls(data["lower_percentile"], data["upper_percentile"], data["sentinel"])
        s.features = data["features"]
        for f, b in data["bounds"].items():
            s.binary[f], s.lower[f], s.upper[f] = b["binary"], b["lower"], b["upper"]
        return s


def bounds_path(config: Config):
    return config.path("artifacts_dir") / BOUNDS_FILE


def save_scaler(scaler: IndexScaler, config: Config, model_version: str) -> None:
    data = {**scaler.to_dict(), "model_version": model_version}
    bounds_path(config).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_scaler(config: Config, model_version: str) -> IndexScaler:
    data = json.loads(bounds_path(config).read_text(encoding="utf-8"))
    if data["model_version"] != model_version:
        raise ValueError(f"Sınırlar model {data['model_version']} için, yüklü model {model_version}. "
                         "Adım 7–8'i yeniden çalıştırın.")
    return IndexScaler.from_dict(data)


def build_index_matrices(config: Config, matrices: dict, model_version: str) -> tuple[dict, IndexScaler]:
    """Her küme için X_index (n, d) float32 döner; diskteki kayıtlı sınırları kullanır."""
    scaler = load_scaler(config, model_version)
    return {name: scaler.transform(X) for name, (_, X, _) in matrices.items()}, scaler


if __name__ == "__main__":
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))

    selection = json.loads((config.path("artifacts_dir") / "selected_features.json").read_text())
    if selection["model_version"] != model.version:
        raise SystemExit("selected_features.json farklı bir model sürümüne ait; adım 7'yi yeniden çalıştırın")
    features = selection["selected_features"]

    scaler = IndexScaler.from_config(config).fit(matrices["fit"][1], features)
    save_scaler(scaler, config, model.version)
    log.info("Sınırlar X_fit'ten hesaplandı ve kaydedildi: %s (d=%d)", bounds_path(config), scaler.d)
    for f in features:
        b = "ikili (muaf)" if scaler.binary[f] else f"[{scaler.lower[f]:.4g}, {scaler.upper[f]:.4g}]"
        log.info("  %-40s %s", f, b)

    report = {"model_version": model.version, "d": scaler.d, "features": features, "splits": {}}
    for name, (_, X, _) in matrices.items():
        X_index = scaler.transform(X)
        present = X_index[X_index != scaler.sentinel]
        report["splits"][name] = {
            "shape": list(X_index.shape),
            "dtype": str(X_index.dtype),
            "c_contiguous": bool(X_index.flags["C_CONTIGUOUS"]),
            "value_range_present": [round(float(present.min()), 4), round(float(present.max()), 4)],
            "only_valid_values": bool(np.all((X_index == scaler.sentinel) | ((X_index >= 0) & (X_index <= 1)))),
            "rows_with_any_missing": round(float((X_index == scaler.sentinel).any(axis=1).mean()), 4),
            "clip_stats": scaler.clip_stats(X),
            "memory_mb": round(X_index.nbytes / 1e6, 2),
        }
        log.info("%-14s X_index=%s  geçerli değerler=%s  eksik içeren satır=%.3f",
                 name, X_index.shape, report["splits"][name]["only_valid_values"],
                 report["splits"][name]["rows_with_any_missing"])

    out = config.path("artifacts_dir") / "reports" / "step8_normalization_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
