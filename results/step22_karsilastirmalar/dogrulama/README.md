# Adım 22 — Doğrulama oranı × strateji (K17, K27 #4)

İdeal sistemde oran 1,0 sabit (yasal güvence); bu tarama bulgu. Üretim: `benchmark.ablation_extra verification`.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_oran_strateji.png` | CPU ↔ düzeltilmeden kalan kritik tutarsızlık, strateji ve puan başına |
| `F2_denetim_tahmini.png` | Rastgele kısımdan tutarsızlık oranı tahmini ve GA |
| `F3_duzeltme_suresi.png` | Oran 1,0'da FIFO ↔ öncelikli sıralamada düzeltme süresi |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_oran_strateji` | Bütün oran × strateji × puan satırları |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_verification.csv` | Oran × strateji × puan |
| `step22_verification_lag.csv` | Sıralama ↔ düzeltme süresi |
| `step22_verification.json` | Koşullar |
