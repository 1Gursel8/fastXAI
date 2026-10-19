"""Adım 7 — Kümülatif Bilgi Kazancına Dayalı Dinamik Öznitelik Seçimi (KD-Tree için).

Üç aşama (spec, proje önerisi):
  (i)   Tüm sütunlar Bilgi Kazancına (IG) göre büyükten küçüğe sıralanır.
  (ii)  Sıralı liste üzerinde VIF ile çoklu doğrusal bağlantı gösteren SÜREKLİ sütunlar elenir;
        ikili sütunlar VIF'ten muaftır, birbirinin tümleyeni olanlar korelasyonla tekilleştirilir.
  (iii) Kalanlar, kümülatif IG oranı required_information_ratio'ya ulaşana kadar eklenir;
        sayı [min_features, max_features] aralığında tutulur.

Kararlar:
- IG hedefi modelin KARARIDIR (ACCEPTED/REJECTED), gerçek etiket değil (K10).
- IG için sürekli sütunlar quantile ile ayrıklaştırılır, NaN kendi bin'ini alır: KD-Tree'de eksik
  değer sentinel ile ayrı tutulduğundan (K9) eksikliğin taşıdığı bilgi de sayılmalıdır.
- VIF yalnızca VIF hesabı içinde medyanla doldurulmuş bir kopya üzerinde hesaplanır;
  X_model ve X_index'e kalıcı doldurma yapılmaz (K9).
- Tüm hesaplar YALNIZCA X_fit üzerindedir.
"""
import json
import logging

import numpy as np
import pandas as pd
from sklearn.metrics import mutual_info_score

from app.config import Config, load_config

log = logging.getLogger(__name__)

NAN_BIN = -1


def is_binary(s: pd.Series) -> bool:
    return set(s.dropna().unique()) <= {0, 1}


def discretize(s: pd.Series, n_bins: int) -> np.ndarray:
    """IG için ayrıklaştırma: ikili → olduğu gibi, sürekli → quantile bin, NaN → ayrı bin."""
    if is_binary(s):
        codes = s
    else:
        codes = pd.qcut(s, n_bins, labels=False, duplicates="drop")
    return codes.fillna(NAN_BIN).astype(np.int64).to_numpy()


def information_gain(X: pd.DataFrame, labels: np.ndarray, n_bins: int) -> pd.Series:
    """Her sütun için IG = I(etiket; ayrıklaştırılmış sütun), nat cinsinden."""
    return pd.Series({c: mutual_info_score(labels, discretize(X[c], n_bins)) for c in X.columns})


def safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    """Pearson korelasyonu; ikisinde de dolu olan satırlar üzerinden. Sabit dizi → 0 (uyarısız)."""
    mask = ~(np.isnan(a) | np.isnan(b))
    a, b = a[mask], b[mask]
    if len(a) < 2:
        return 0.0
    a, b = a - a.mean(), b - b.mean()
    denom = np.sqrt((a ** 2).sum() * (b ** 2).sum())
    return 0.0 if denom == 0 else float((a * b).sum() / denom)


def vif_of_candidate(candidate: np.ndarray, selected: np.ndarray) -> float:
    """Adayın, seçilmiş sürekli sütunlar üzerine regresyonundan VIF = 1 / (1 − R²)."""
    if selected.shape[1] == 0:
        return 1.0
    A = np.column_stack([np.ones(len(candidate)), selected])
    coef, *_ = np.linalg.lstsq(A, candidate, rcond=None)
    resid = candidate - A @ coef
    ss_tot = ((candidate - candidate.mean()) ** 2).sum()
    if ss_tot == 0:
        return np.inf
    r2 = 1 - (resid ** 2).sum() / ss_tot
    return np.inf if r2 >= 1 else float(1 / (1 - r2))


def select_features(X_fit: pd.DataFrame, labels: np.ndarray, config: Config) -> dict:
    fs = config.feature_selection
    ig = information_gain(X_fit, labels, fs.ig_n_bins).sort_values(ascending=False)
    ig = ig[ig > 0]                                   # sabit / bilgisiz sütunlar aday değil

    # VIF için: örneklem + yalnızca hesap içinde medyan doldurma
    rng = np.random.default_rng(config.clustering.random_seed)
    n = min(fs.vif_sample_rows, len(X_fit))
    sample = X_fit.iloc[np.sort(rng.choice(len(X_fit), n, replace=False))]
    if fs.vif_nan_fill != "median":
        raise ValueError(f"Desteklenmeyen vif_nan_fill: {fs.vif_nan_fill}")
    sample_filled = sample.fillna(sample.median())

    survivors, rejected = [], []
    selected_cont, selected_bin = [], []
    for col in ig.index:
        binary = is_binary(X_fit[col])
        if binary:
            # ikili: VIF yok; seçilmiş bir ikiliyle neredeyse aynı/tümleyen ise ele.
            # Korelasyon örneklemde değil X_fit'in TAMAMINDA hesaplanır: nadir bir ikili sütun
            # örneklemde sabit (hep 0) çıkabilir ve kopya olup olmadığı denetlenemez.
            dup = None
            col_values = X_fit[col].to_numpy(np.float64)
            for other in selected_bin:
                rho = safe_corr(col_values, X_fit[other].to_numpy(np.float64))
                if abs(rho) >= fs.binary_corr_threshold:
                    dup = (other, round(float(rho), 4))
                    break
            if dup:
                rejected.append({"feature": col, "reason": "binary_duplicate",
                                 "of": dup[0], "corr": dup[1]})
                continue
            selected_bin.append(col)
            survivors.append({"feature": col, "binary": True, "vif": None})
        else:
            vif = vif_of_candidate(sample_filled[col].to_numpy(np.float64),
                                   sample_filled[selected_cont].to_numpy(np.float64))
            if vif >= fs.vif_threshold:
                rejected.append({"feature": col, "reason": "vif", "vif": round(vif, 2)})
                continue
            selected_cont.append(col)
            survivors.append({"feature": col, "binary": False, "vif": round(vif, 3)})

    # (iii) kümülatif oran — payda: VIF/tekilleştirme sonrası kalan listenin toplam IG'si
    total = float(sum(ig[s["feature"]] for s in survivors))
    cumulative, chosen = 0.0, []
    for s in survivors:
        if len(chosen) >= fs.max_features:
            break
        if len(chosen) >= fs.min_features and cumulative / total >= fs.required_information_ratio:
            break
        cumulative += ig[s["feature"]]
        chosen.append({**s, "ig": round(float(ig[s["feature"]]), 6),
                       "cumulative_ratio": round(cumulative / total, 4),
                       "missing_ratio": round(float(X_fit[s["feature"]].isna().mean()), 4)})

    ratio_reached = cumulative / total
    n_needed = next((i + 1 for i, r in enumerate(np.cumsum([ig[s["feature"]] for s in survivors]) / total)
                     if r >= fs.required_information_ratio), len(survivors))
    return {
        "selected_features": [c["feature"] for c in chosen],
        "details": chosen,
        "d": len(chosen),
        "ig_target": fs.ig_target,
        "information_ratio_reached": round(ratio_reached, 4),
        "required_information_ratio": fs.required_information_ratio,
        "stopped_by": ("max_features" if len(chosen) == fs.max_features
                       and ratio_reached < fs.required_information_ratio else "ratio"),
        "n_features_needed_for_ratio": n_needed,
        "n_candidates": int(len(ig)),
        "n_survivors_after_vif": len(survivors),
        "rejected_top": rejected[:30],
        "n_rejected": {"vif": sum(r["reason"] == "vif" for r in rejected),
                       "binary_duplicate": sum(r["reason"] == "binary_duplicate" for r in rejected)},
        "ig_ranking_top30": {c: round(float(v), 6) for c, v in ig.head(30).items()},
    }


def partition_profile(X: pd.DataFrame, features: list[str], labels: np.ndarray) -> dict:
    """Katı bölmeler: seçili ikili sütun değerleri + seçili sütunların eksiklik deseni.

    Farklı bölmedeki iki başvuru KD-Tree'de asla eşleşemez (K9 sentinel, ikili mesafe = 1).
    Bölme başına düşen kayıt sayısı hit oranının üst sınırını etkiler (adım 11–13).
    """
    keys = pd.DataFrame(index=X.index)
    for f in features:
        keys[f] = X[f].isna().map({True: "NaN", False: ""}) if not is_binary(X[f]) else X[f].astype(str)
        if is_binary(X[f]):
            keys[f] = keys[f].where(X[f].notna(), "NaN")
    key = keys.astype(str).agg("|".join, axis=1)
    out = {}
    for name, mask in (("all", np.ones(len(X), bool)), ("accept", labels == 0), ("reject", labels == 1)):
        counts = key[mask].value_counts()
        out[name] = {
            "n_rows": int(mask.sum()),
            "n_partitions": int(len(counts)),
            "largest_partition_share": round(float(counts.iloc[0] / mask.sum()), 4),
            "rows_in_partitions_lt_100": int(counts[counts < 100].sum()),
            "top5_partition_sizes": counts.head(5).astype(int).tolist(),
        }
    return out


def selected_features_path(config: Config):
    return config.path("artifacts_dir") / "selected_features.json"


def load_selected_features(config: Config) -> list[str]:
    return json.loads(selected_features_path(config).read_text(encoding="utf-8"))["selected_features"]


if __name__ == "__main__":
    from app.models.decision import load_threshold
    from app.models.xgboost_model import XGBModel, model_dir
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    _, X_fit, y_fit = matrices["fit"]
    model = XGBModel.load(model_dir(config))

    if config.feature_selection.ig_target == "model_decision":
        threshold = load_threshold(config, model.version)
        labels = (model.predict_proba(X_fit) >= threshold).astype(np.int64)   # 1 = REJECTED
    elif config.feature_selection.ig_target == "target":
        labels = y_fit.to_numpy()
    else:
        raise ValueError(f"Bilinmeyen ig_target: {config.feature_selection.ig_target}")

    result = select_features(X_fit, labels, config)
    result["model_version"] = model.version
    result["partitions_fit"] = partition_profile(X_fit, result["selected_features"], labels)

    # Bilgi amaçlı: adım 6'daki mean|SHAP| sıralamasıyla örtüşme
    shap_report = config.path("artifacts_dir") / "reports" / "step6_shap_report.json"
    if shap_report.exists():
        shap_top = list(json.loads(shap_report.read_text())["top15_mean_abs_shap_test"])[:10]
        result["overlap_with_mean_abs_shap_top10"] = sorted(set(shap_top) & set(result["selected_features"]))

    for c in result["details"]:
        log.info("%-45s IG=%.4f  VIF=%s  ikili=%s  eksik=%.3f  kümülatif=%.3f",
                 c["feature"], c["ig"], c["vif"], c["binary"], c["missing_ratio"], c["cumulative_ratio"])
    log.info("d=%d, ulaşılan oran=%.3f (hedef %.2f, durma: %s, hedef için gereken: %d)",
             result["d"], result["information_ratio_reached"], result["required_information_ratio"],
             result["stopped_by"], result["n_features_needed_for_ratio"])
    log.info("Elenen: %s", result["n_rejected"])
    for k, v in result["partitions_fit"].items():
        log.info("Bölmeler [%s]: %d bölme, en büyüğü %%%.1f, <100 kayıtlı bölmelerde %d satır",
                 k, v["n_partitions"], v["largest_partition_share"] * 100, v["rows_in_partitions_lt_100"])

    selected_features_path(config).write_text(json.dumps(result, indent=2, ensure_ascii=False),
                                              encoding="utf-8")
    log.info("Kaydedildi: %s", selected_features_path(config))
