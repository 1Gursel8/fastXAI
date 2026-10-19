"""Adım 2 — Dört yönlü, örtüşmesiz, katmanlı (stratified) veri bölme.

    Tüm veri ─┬─ X_train (%60) ─┬─ X_fit (%85)  → XGBoost eğitimi, tüm fit işlemleri, indeks
              │                 └─ X_val (%15)  → karar eşiği, golden-section (indekse girmez)
              └─ X_temp (%40) ──┬─ X_centroid_pool (%50) → yalnızca çıkarım, red ağacı genişletme
                                └─ X_test (%50)          → yalnızca değerlendirme

Bölme sonuçları SK_ID_CURR listeleri olarak diske yazılır; sonraki tüm adımlar bölmeyi
yeniden hesaplamak yerine bu listeleri okur (ILERLEME.md K2).
"""
import json
import logging

import pandas as pd
from sklearn.model_selection import train_test_split

from app.config import Config, load_config

log = logging.getLogger(__name__)

SPLIT_NAMES = ("fit", "val", "centroid_pool", "test")


def make_splits(ids: pd.Series, y: pd.Series, config: Config) -> dict[str, pd.Series]:
    """Her küme için SK_ID_CURR listesi döner. Listeler orijinal veri sırasındadır."""
    sp = config.split
    idx = ids.index.to_numpy()

    train_idx, temp_idx = train_test_split(
        idx, test_size=sp.temp_size, random_state=sp.random_state, stratify=y.iloc[idx])
    pool_idx, test_idx = train_test_split(
        temp_idx, test_size=sp.test_size_of_temp, random_state=sp.random_state,
        stratify=y.iloc[temp_idx])
    fit_idx, val_idx = train_test_split(
        train_idx, test_size=sp.val_size_of_train, random_state=sp.random_state,
        stratify=y.iloc[train_idx])

    parts = {"fit": fit_idx, "val": val_idx, "centroid_pool": pool_idx, "test": test_idx}
    # Orijinal sıraya dön: sequential clustering'in sabit sırası (fixed_order) veriye bağlı kalır
    return {name: ids.iloc[sorted(part)].reset_index(drop=True) for name, part in parts.items()}


def check_no_overlap(splits: dict[str, pd.Series], ids: pd.Series) -> None:
    """Kümeler kesişmez ve birleşimleri tüm veriyi kapsar; aksi halde hata verir."""
    seen = set()
    for name, part in splits.items():
        s = set(part)
        if len(s) != len(part):
            raise ValueError(f"{name} kümesinde tekrar eden ID var")
        overlap = seen & s
        if overlap:
            raise ValueError(f"{name} kümesi diğerleriyle {len(overlap)} ID paylaşıyor")
        seen |= s
    if seen != set(ids):
        raise ValueError(f"Bölme tüm veriyi kapsamıyor: {len(seen)} / {len(ids)}")


def splits_dir(config: Config):
    return config.path("artifacts_dir") / "splits"


def save_splits(splits: dict[str, pd.Series], y_by_id: pd.Series, config: Config) -> dict:
    out = splits_dir(config)
    out.mkdir(parents=True, exist_ok=True)
    id_col = config.data.id_column
    total = sum(len(p) for p in splits.values())
    summary = {}
    for name, part in splits.items():
        part.to_frame(id_col).to_csv(out / f"{name}_ids.csv", index=False)
        summary[name] = {
            "n": len(part),
            "share": round(len(part) / total, 4),
            "target_rate": round(float(y_by_id.loc[part].mean()), 4),
        }
    (out / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def load_splits(config: Config) -> dict[str, pd.Series]:
    out = splits_dir(config)
    id_col = config.data.id_column
    return {name: pd.read_csv(out / f"{name}_ids.csv")[id_col] for name in SPLIT_NAMES}


def select(ids: pd.Series, X: pd.DataFrame, y: pd.Series, split_ids: pd.Series):
    """Bir kümenin (ids, X, y) parçalarını orijinal sırayı koruyarak döner."""
    mask = ids.isin(split_ids).to_numpy()
    return (ids[mask].reset_index(drop=True),
            X[mask].reset_index(drop=True),
            y[mask].reset_index(drop=True))


if __name__ == "__main__":
    from app.pipeline.data_loading import load_and_clean

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    ids, X, y, _ = load_and_clean(config)
    splits = make_splits(ids, y, config)
    check_no_overlap(splits, ids)
    summary = save_splits(splits, pd.Series(y.to_numpy(), index=ids), config)
    for name, s in summary.items():
        log.info("%-14s n=%6d  pay=%.4f  temerrüt=%.4f", name, s["n"], s["share"], s["target_rate"])
    log.info("Bölmeler yazıldı: %s", splits_dir(config))
