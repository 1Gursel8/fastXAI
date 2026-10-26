# Adım 22 — Sistem düzeyi karşılaştırma (Docker): S1 / S2 / S3 ve sistem bileşenleri

Kararlar K27 #5–#7 (Docker Compose, kapalı döngü + tepe profili, aynı 6 çekirdek) ve verilenKararlarAdim22. Üretim: `benchmark.system_compare calibrate|run`, özet `benchmark.system_summary`, görseller `benchmark.generate_reports step22`. Ham veri `data/raw/<grup>/<koşul>/<tekrar>/` (requests.csv.gz: her istek; snapshots.csv: 0,5 sn'de bir kuyruklar ve Redis; docker_stats.csv: konteyner CPU/RAM; host_cpu.csv; run.json).

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_hazir_olma.png` | Kapalı döngü: eşzamanlılık ↔ açıklamanın hazır olması p50 / p99 |
| `F2_ilk_yanit.png` | Kapalı döngü: eşzamanlılık ↔ ilk yanıt p50 / p99 |
| `F3_islem_hizi_kaynak.png` | İşlem hızı, CPU ve bellek |
| `F4_s3_iki_sure.png` | S3: ön açıklama ↔ kendi gerçek açıklaması |
| `F5_zaman_serisi_tepe_alti.png` | Zaman serisi (tepe_alti): gönderim, acil kuyruk, hazır p95, CPU |
| `F5_zaman_serisi_tepe_ustu.png` | Zaman serisi (tepe_ustu): gönderim, acil kuyruk, hazır p95, CPU |
| `F6_tepe_karsilastirma.png` | Tepe profili: tepede hazır p95, tepe CPU, toplam CPU |
| `F7_geri_basinc_cpu_sinirli.png` | CPU sınırlı düzende geri basınç açık/kapalı, doğrulama kapalı, eşik taraması |
| `F8_aof_ilk_kosum.png` | AOF açık/kapalı, koşum sırası ↔ tepe gecikmesi |
| `F9_worker_havuzu.png` | prefork ↔ solo |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kapali_dongu` | Sistem × eşzamanlılık |
| `T2_tepe_profili` | Tepe profili: gecikme, kuyruk, tepe/toplam CPU, S2'ye göre azalma |
| `T3_geri_basinc` | Geri basınç koşulları |
| `T4_aof` | AOF koşumları ve Redis kalıcılık göstergeleri |
| `T5_worker_havuzu` | Worker havuzu |
| `T6_protokol` | Grup başına deneme / geçerli / geçersiz, dış CPU, istemci gecikmesi, TreeSHAP kayması |
| `T7_kalibrasyon` | Kalibrasyon ölçümleri ve profil kuralı |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_load_kapali_dongu.csv` | Kapalı döngü: sistem × kullanıcı × tekrar özeti |
| `step22_load_tepe_profili.csv` | Tepe profili (ana kollar): aşama başına gecikme, CPU, kuyruk |
| `step22_load_tepe_profili_api4.csv` | Tepe profili, API 4 süreçli S2/S3 (D10) |
| `step22_load_geri_basinc.csv` | Geri basınç ve eşik taraması, CPU sınırlı |
| `step22_load_aof.csv` | Redis AOF açık ↔ kapalı, koşum sırası |
| `step22_load_worker_havuzu.csv` | prefork ↔ solo |
| `step22_load_kalibrasyon.csv` | Kalibrasyon koşumlarının özeti |
| `step22_load_timeseries.csv.gz` | Açık döngü koşumlarının saniyelik zaman serisi |
| `step22_load_runs.csv` | Bütün denemeler ve geçerlilik ölçütleri |
| `step22_calibration.json` | Kalibrasyon ve profiller |
| `raw/` | Ham koşum verisi |
