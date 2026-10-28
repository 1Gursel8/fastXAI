# Adım 23 — Uçtan uca uzun koşum (spec §7.3): S3 / S2 / S1, 2'şer saat

Bütün sistem Docker Compose'da, dedup dışında hiçbir bileşen kapatılmadan (D3), tepe-vadi profiliyle; istek düzeyindeki tam veri git dışında (code/artifacts/step23/raw.noindex/, K28 #4).

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_zaman_serisi.png` | İki saat: gönderim, ilk yanıt ve hazır p95, kuyruklar, CPU |
| `F2_bir_dongu.png` | 1. döngünün tepesi yakından |
| `F3_bellek.png` | Konteyner grubu başına bellek (sızıntı denetimi) |
| `F4_dongu_basina.png` | Döngü başına p99 ve TreeSHAP (bozulma denetimi) |
| `F5_iki_sure.png` | Açıklamanın hazır olması; S3'te kendi gerçek açıklaması (CDF) |
| `F6_s3_anlik_goruntuler.png` | S3: 30 sn'lik hit/served, tutarsızlık, doğrulama süresi |
| `F7_gecerlilik.png` | VM dışı CPU ve istemci gecikmesi |
| `F8_cpu_bilesenleri.png` | CPU'nun bileşenlere dağılımı, tepe ↔ durgun |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_sistem_ozeti` | Sistem başına süreler, hata, CPU, bellek |
| `T2_dongu_basina` | Döngü × aşama |
| `T3_bellek_egimi` | Bellek eğimi |
| `T4_s3_dogrulama` | S3 doğrulama hattı |
| `T5_adim22_ile` | Adım 22 kısa tepe ↔ adım 23 |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step23_e2e_summary.csv` | Sistem başına özet |
| `step23_e2e_seconds.csv.gz` | Saniyelik: gönderim, gecikme yüzdelikleri, kuyruklar, broker, VM, konteyner CPU/bellek, dış CPU |
| `step23_e2e_windows30.csv` | Spec'in 30 sn anlık görüntüleri ve pencere geçerliliği |
| `step23_e2e_cycles.csv` | Döngü × aşama |
| `step23_e2e_requests_sample.csv.gz` | %5 istek örneklemi |
| `step23_e2e_runs.json` | Koşullar ve koşum kayıtları |
