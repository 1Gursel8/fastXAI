# Adım 22 — Model yeniden eğitim oynaklığı (K27 #8)

XGBoost random_state 43/44/45 ile bütün hat; sistemin modeli (42) değişmez. Üretim: `benchmark.ablation_extra seeds`.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_tohum_oynakligi.png` | Tohum başına val/test kapsam ve tutarsızlık |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_tohumlar` | Tohum başına bütün ayarlar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_model_seeds.csv` | Tohum başına satır |
| `step22_model_seeds.json` | Koşullar |
