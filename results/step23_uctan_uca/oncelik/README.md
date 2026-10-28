# Adım 23 — Sınıra yakın ön açıklamaların doğrulamada önceliği (K27 #10, D1)

S3 ideal (API 4 süreç), kısa tepe-vadi profili; öncelik açık ↔ kapalı, koşul başına 3 tekrar.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_gecikme_dagilimi.png` | Doğrulama gecikmesinin yüzdelikleri: sınıra yakın / uzak, açık / kapalı |
| `F2_gruplar.png` | p50 / p95 gecikme; bütün doğrulamalar ve ana nedeni değişenler |
| `F3_bekleyenler.png` | Bekleyen doğrulamalar ve öncelikli küme (zaman serisi) |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_oncelik` | Grup × alt küme gecikmeleri |
| `T2_kosumlar` | Koşum başına: hata, sunulan pay, acil hat |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step23_priority_delays.csv` | Koşum × grup × alt küme: n, gecikme p50/p95/p99/en çok |
| `step23_priority_quantiles.csv` | Gecikme yüzdelikleri (1–99) |
| `step23_priority_runs.csv` | Koşum özetleri |
| `step23_priority_timeseries.csv.gz` | Saniyelik kuyruklar |
| `step23_priority_requests_sample.csv.gz` | %5 istek örneklemi |
| `step23_priority.json` | Koşullar |
