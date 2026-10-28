# Adım 23 / K30 — Dayanıklılık (her sistem 2 saat, S1 üstü tepe)

Dört döngü; her döngüde S1'in kapasitesinin üstünde düz tepe. Sızıntı (bellek eğimi) ve tepelerin döngüden döngüye kötüleşmesi aranır.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_dongu_tepeleri.png` | Döngü başına tepe p99 (ilk yanıt, hazır) |
| `F2_bellek.png` | Bellek zaman serisi (bütün konteynerler, API) |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_dayaniklilik` | Sistem başına özet |
| `T2_takilma_taramasi` | Takılma taraması (K30 koşumlarının hepsi) |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step23_dayaniklilik_summary.csv` | Sistem özetleri |
| `step23_dayaniklilik_cycles.csv` | Döngü × aşama |
| `step23_dayaniklilik_seconds.csv.gz` | Saniyelik zaman serisi |
| `step23_dayaniklilik_windows30.csv` | 30 sn anlık görüntüler (spec §7.3) |
| `step23_dayaniklilik_recovery.csv` | Tepe sonrası boşalma |
| `step23_dayaniklilik_requests_sample.csv.gz` | %5 istek örneklemi |
