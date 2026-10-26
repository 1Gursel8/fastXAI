# Adım 22 — Öznitelik uzaylarının karşılaştırması: A, B, D yöntemleri

Her öznitelik uzayı (d kolları ve öznitelik kolları) üç yöntemle değerlendirildi (K12): A rastgele çiftler (spec §7.2), B yerel en yakın komşu, D mesafeye göre katmanlı çiftler (adil karşılaştırma için birincil). Üretim: `benchmark.ablation_extra spaces`.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_uzay_yontemleri.png` | Uzay başına ρ (A, B, D), B'de eşik içi pay ve top-1 |
| `F2_mesafe_top1.png` | Mesafe bin'i ↔ top-1 (B ve D), uzay başına |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_uzay_yontemleri` | Bütün ölçüler |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_space_methods.csv` | Uzay başına özet |
| `step22_space_bins.csv` | B ve D mesafe bin'leri |
| `step22_space_methods.json` | Koşullar |
