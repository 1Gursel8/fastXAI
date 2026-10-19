"""Adım 1 — Veri yükleme ve deterministik temizlik.

Bu modüldeki dönüşümler hiçbir veri istatistiği (medyan, kategori listesi, min/max vb.)
kullanmaz; her satır diğer satırlardan bağımsız dönüştürülür. Bu nedenle bölmeden ÖNCE
tüm veriye uygulanması veri sızıntısı yaratmaz (ILERLEME.md K2, adım 2).

İstatistik gerektiren önişleme (eksik doldurma, one-hot) adım 3'te, yalnızca X_fit
üzerinden fit edilerek yapılır.
"""
import json
import logging

import numpy as np
import pandas as pd

from app.config import Config, load_config

log = logging.getLogger(__name__)

ANOMALY_FLAG_COLUMN = "DAYS_EMPLOYED_ANOM"


def load_raw(config: Config) -> pd.DataFrame:
    path = config.path("dataset")
    df = pd.read_csv(path)
    log.info("Ham veri yüklendi: %s — %d satır x %d sütun", path.name, *df.shape)
    return df


def clean_deterministic(df: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Satır bazlı, istatistiksiz temizlik. Girdi DataFrame'i değiştirilmez."""
    pp = config.preprocessing
    df = df.copy()

    # 1) DAYS_EMPLOYED anomalisi: 365243 gün (~1000 yıl) gerçek bir değer değil;
    #    emekli/işsiz başvuranları işaretleyen bir kod. Bilgi bayrakta korunur.
    anomaly = df["DAYS_EMPLOYED"] == pp.days_employed_anomaly
    df[ANOMALY_FLAG_COLUMN] = anomaly.astype(np.int8)
    df.loc[anomaly, "DAYS_EMPLOYED"] = np.nan

    # 2) Geçersiz kategori kodları (ör. "XNA") → "MISSING"
    categorical = df.select_dtypes(exclude="number").columns
    for col in categorical:
        df[col] = df[col].replace(pp.invalid_categories, pp.categorical_fill)

    # 3) Y/N sütunları → 1/0 (one-hot'a gerek yok, zaten ikili)
    for col in pp.yes_no_columns:
        unexpected = set(df[col].dropna().unique()) - {"Y", "N"}
        if unexpected:
            raise ValueError(f"{col} sütununda beklenmeyen değerler: {unexpected}")
        df[col] = df[col].map({"Y": 1, "N": 0}).astype(np.int8)

    return df


def split_id_target(df: pd.DataFrame, config: Config):
    """ID ve hedefi özniteliklerden ayırır. ID modele girmez, yalnızca izleme için taşınır."""
    id_col, target_col = config.data.id_column, config.data.target_column
    if not df[id_col].is_unique:
        raise ValueError(f"{id_col} benzersiz değil")
    ids = df[id_col].reset_index(drop=True)
    y = df[target_col].astype(np.int8).reset_index(drop=True)
    X = df.drop(columns=[id_col, target_col]).reset_index(drop=True)
    return ids, X, y


def build_report(raw: pd.DataFrame, X: pd.DataFrame, y: pd.Series, config: Config) -> dict:
    pp = config.preprocessing
    missing = X.isna().mean()
    categorical = X.select_dtypes(exclude="number").columns.tolist()
    anomaly = X[ANOMALY_FLAG_COLUMN] == 1
    return {
        "raw_shape": list(raw.shape),
        "X_shape": list(X.shape),
        "target_rate": round(float(y.mean()), 4),
        "target_counts": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
        "days_employed_anomaly_rows": int(anomaly.sum()),
        "target_rate_anomaly": round(float(y[anomaly].mean()), 4),
        "target_rate_non_anomaly": round(float(y[~anomaly].mean()), 4),
        "invalid_category_replacements": {
            col: int((raw[col].isin(pp.invalid_categories)).sum())
            for col in raw.select_dtypes(exclude="number").columns
            if raw[col].isin(pp.invalid_categories).any()
        },
        "n_numeric_columns": int(X.shape[1] - len(categorical)),
        "n_categorical_columns": len(categorical),
        "categorical_columns": categorical,
        "n_columns_with_missing": int((missing > 0).sum()),
        "n_columns_missing_over_50pct": int((missing > 0.5).sum()),
        "missing_ratio_top10": missing.sort_values(ascending=False).head(10).round(4).to_dict(),
    }


def load_and_clean(config: Config):
    """Adım 1'in tamamı: (ids, X, y, report) döner."""
    raw = load_raw(config)
    cleaned = clean_deterministic(raw, config)
    ids, X, y = split_id_target(cleaned, config)
    report = build_report(raw, X, y, config)
    log.info("Temizlenmiş veri: X=%s, temerrüt oranı=%.4f", X.shape, report["target_rate"])
    log.info("DAYS_EMPLOYED anomalisi: %d satır", report["days_employed_anomaly_rows"])
    log.info("Eksik değer içeren sütun: %d (>%%50 eksik: %d)",
             report["n_columns_with_missing"], report["n_columns_missing_over_50pct"])
    return ids, X, y, report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    _, _, _, report = load_and_clean(config)
    out_dir = config.path("artifacts_dir") / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "step1_data_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out_path)
