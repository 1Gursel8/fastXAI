"""Adım 14 — Tek başvuru için numpy tabanlı hızlı önişleme yolu.

Neden: Tek satırlık istekte pandas yolu (clean_deterministic → Preprocessor.transform →
IndexScaler.transform) ~12 ms sürüyor ve önbellek kazancını gizliyordu (TreeSHAP ~2 ms).
Bu yol AYNI dönüşümleri önceden hesaplanmış indeks tablolarıyla doğrudan numpy dizilerine uygular.

Sözleşme: çıktılar pandas yoluyla BİT DÜZEYİNDE aynıdır (test_fast_path_matches_pandas_path).
Kaynak kurallar değişirse (adım 1, 3, 8) bu modül de güncellenmeli; parite testi bunu yakalar.
"""
import numpy as np

from app.pipeline.data_loading import ANOMALY_FLAG_COLUMN


class FastRowTransformer:
    def __init__(self, config, pre, scaler):
        pp = config.preprocessing
        self.anomaly_value = float(pp.days_employed_anomaly)
        self.invalid = set(pp.invalid_categories)
        self.fill = pp.categorical_fill
        self.yes_no = set(pp.yes_no_columns)
        out_pos = {c: i for i, c in enumerate(pre.output_columns)}
        self.n_out = len(pre.output_columns)
        self.anom_pos = out_pos[ANOMALY_FLAG_COLUMN]
        self.days_employed_pos = out_pos["DAYS_EMPLOYED"]
        self.numeric = [(c, out_pos[c]) for c in pre.numeric_columns if c != ANOMALY_FLAG_COLUMN]
        # kategorik: sütun → {kategori: çıktı konumu}
        self.onehot = {col: {cat: out_pos[pre._onehot_name(col, cat)] for cat in cats}
                       for col, cats in pre.categories.items()}
        # X_index: seçili sütunların X_model içindeki konumları ve sınırları
        self.idx_pos = np.array([out_pos[f] for f in scaler.features])
        self.idx_binary = np.array([scaler.binary[f] for f in scaler.features])
        self.idx_lo = np.array([scaler.lower[f] for f in scaler.features], dtype=np.float64)
        self.idx_hi = np.array([scaler.upper[f] for f in scaler.features], dtype=np.float64)
        self.sentinel = scaler.sentinel

    def transform(self, features: dict) -> tuple[np.ndarray, np.ndarray, dict]:
        """Döner: (x_model (n_out,) float32, x_index (d,) float32, görülmemiş kategoriler)."""
        x = np.zeros(self.n_out, dtype=np.float32)               # one-hot varsayılanı 0
        for c, pos in self.numeric:
            v = features[c]
            if c in self.yes_no:
                x[pos] = 1.0 if v == "Y" else 0.0
            else:
                x[pos] = np.nan if v is None else np.float32(float(v))
        # adım 1: DAYS_EMPLOYED anomalisi → NaN + bayrak (float64 karşılaştırma, pandas yoluyla aynı)
        de = features["DAYS_EMPLOYED"]
        is_anom = de is not None and float(de) == self.anomaly_value
        x[self.anom_pos] = 1.0 if is_anom else 0.0
        if is_anom:
            x[self.days_employed_pos] = np.nan
        unseen = {}
        for col, cats in self.onehot.items():
            v = features[col]
            v = self.fill if v is None or v in self.invalid else str(v)
            pos = cats.get(v)
            if pos is None:
                unseen[col] = 1                                   # görülmemiş kategori → hepsi 0
            else:
                x[pos] = 1.0
        # adım 8: Min-Max + kırpma, ikililer muaf, NaN → sentinel
        sel = x[self.idx_pos].astype(np.float64)
        nan = np.isnan(sel)
        scaled = np.where(self.idx_binary, sel, np.clip((sel - self.idx_lo) / (self.idx_hi - self.idx_lo), 0.0, 1.0))
        x_index = np.where(nan, self.sentinel, scaled).astype(np.float32)
        return x, x_index, unseen
