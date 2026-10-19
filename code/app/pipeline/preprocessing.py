"""Adım 3 — İstatistik gerektiren önişleme: kategorik doldurma + one-hot.

Tüm "öğrenme" (hangi sütun kategorik, her sütunda hangi kategoriler var, çıktı sütun sırası)
YALNIZCA X_fit üzerinden yapılır; val/centroid_pool/test ve çalışma anındaki istekler bu
kurallarla aynen dönüştürülür (ILERLEME.md K2).

Sayısal NaN'lar DOLDURULMAZ (ILERLEME.md K9): XGBoost NaN için öğrenilmiş dal yönü kullanır,
TreeSHAP NaN'ı destekler.

Çıktı X_model float32'dir: XGBoost girdiyi zaten içeride float32'ye çevirdiğinden bu,
modelin gördüğü değerleri değiştirmez; yalnızca belleği yarıya indirir.
"""
import json
import logging
import re

import numpy as np
import pandas as pd

from app.config import Config, load_config

log = logging.getLogger(__name__)

ONEHOT_SEPARATOR = "__"


def _safe_name(text: str) -> str:
    """XGBoost/JSON için güvenli sütun adı: harf, rakam ve alt çizgi dışındaki karakterler → _"""
    return re.sub(r"_+", "_", re.sub(r"[^0-9A-Za-z]", "_", str(text))).strip("_")


class Preprocessor:
    def __init__(self, categorical_fill: str):
        self.categorical_fill = categorical_fill
        self.numeric_columns: list[str] = []
        self.categories: dict[str, list[str]] = {}
        self.output_columns: list[str] = []

    @property
    def is_fitted(self) -> bool:
        return bool(self.output_columns)

    def fit(self, X_fit: pd.DataFrame) -> "Preprocessor":
        categorical = X_fit.select_dtypes(exclude="number").columns.tolist()
        self.numeric_columns = [c for c in X_fit.columns if c not in categorical]
        self.categories = {
            col: sorted(X_fit[col].fillna(self.categorical_fill).unique().tolist())
            for col in categorical
        }
        onehot = [self._onehot_name(col, cat)
                  for col, cats in self.categories.items() for cat in cats]
        self.output_columns = self.numeric_columns + onehot
        if len(set(self.output_columns)) != len(self.output_columns):
            raise ValueError("Güvenli ad dönüşümü sonrası çakışan sütun adları oluştu")
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if not self.is_fitted:
            raise RuntimeError("Preprocessor fit edilmedi")
        missing = set(self.numeric_columns) | set(self.categories)
        missing -= set(X.columns)
        if missing:
            raise ValueError(f"Girdide eksik sütunlar: {sorted(missing)}")

        parts = [X[self.numeric_columns].astype(np.float32)]
        for col, cats in self.categories.items():
            values = X[col].fillna(self.categorical_fill)
            # X_fit'te görülmemiş kategori → tüm one-hot sütunları 0
            onehot = pd.DataFrame(
                {self._onehot_name(col, cat): (values == cat).to_numpy(np.float32)
                 for cat in cats},
                index=X.index)
            parts.append(onehot)
        return pd.concat(parts, axis=1)[self.output_columns]

    def unseen_category_counts(self, X: pd.DataFrame) -> dict[str, int]:
        """Her kategorik sütunda X_fit'te görülmemiş değere sahip satır sayısı."""
        counts = {}
        for col, cats in self.categories.items():
            n = int((~X[col].fillna(self.categorical_fill).isin(cats)).sum())
            if n:
                counts[col] = n
        return counts

    @staticmethod
    def _onehot_name(col: str, cat: str) -> str:
        return f"{col}{ONEHOT_SEPARATOR}{_safe_name(cat)}"

    # --- kalıcılık: şeffaf ve okunabilir olması için JSON ---
    def to_dict(self) -> dict:
        return {
            "categorical_fill": self.categorical_fill,
            "numeric_columns": self.numeric_columns,
            "categories": self.categories,
            "output_columns": self.output_columns,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Preprocessor":
        p = cls(data["categorical_fill"])
        p.numeric_columns = data["numeric_columns"]
        p.categories = data["categories"]
        p.output_columns = data["output_columns"]
        return p

    def save(self, path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path) -> "Preprocessor":
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


def preprocessor_path(config: Config):
    return config.path("artifacts_dir") / "preprocessor.json"


def build_model_matrices(config: Config, fit_new: bool = False):
    """Adım 1-3'ü zincirler: her küme için (ids, X_model, y) döner.

    fit_new=True ise Preprocessor X_fit üzerinde yeniden fit edilip diske yazılır;
    aksi halde diskteki kayıtlı Preprocessor kullanılır.
    """
    from app.pipeline.data_loading import load_and_clean
    from app.pipeline.splitting import SPLIT_NAMES, load_splits, select

    ids, X, y, _ = load_and_clean(config)
    splits = load_splits(config)
    parts = {name: select(ids, X, y, splits[name]) for name in SPLIT_NAMES}

    path = preprocessor_path(config)
    if fit_new or not path.exists():
        pre = Preprocessor(config.preprocessing.categorical_fill).fit(parts["fit"][1])
        path.parent.mkdir(parents=True, exist_ok=True)
        pre.save(path)
        log.info("Preprocessor X_fit üzerinde fit edildi ve kaydedildi: %s", path)
    else:
        pre = Preprocessor.load(path)

    matrices = {name: (p_ids, pre.transform(p_X), p_y) for name, (p_ids, p_X, p_y) in parts.items()}
    return matrices, pre, parts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, pre, parts = build_model_matrices(config, fit_new=True)

    report = {
        "n_numeric_columns": len(pre.numeric_columns),
        "n_categorical_source_columns": len(pre.categories),
        "n_onehot_columns": len(pre.output_columns) - len(pre.numeric_columns),
        "n_output_columns": len(pre.output_columns),
        "categories_per_column": {c: len(v) for c, v in pre.categories.items()},
        "splits": {},
    }
    for name, (_, X_model, _) in matrices.items():
        report["splits"][name] = {
            "shape": list(X_model.shape),
            "dtype": str(X_model.dtypes.unique().tolist()),
            "numeric_nan_ratio": round(float(X_model[pre.numeric_columns].isna().mean().mean()), 4),
            "unseen_categories": pre.unseen_category_counts(parts[name][1]),
            "memory_mb": round(X_model.memory_usage(deep=True).sum() / 1e6, 1),
        }
        log.info("%-14s X_model=%s  bilinmeyen kategori=%s",
                 name, X_model.shape, report["splits"][name]["unseen_categories"] or "yok")

    out = config.path("artifacts_dir") / "reports" / "step3_preprocessing_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
