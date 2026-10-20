# Adım 13 — Çevrimdışı doğruluk ölçümü (test kümesi): rapor çıktıları

Üretim: `python -m benchmark.offline_eval` ve `python -m benchmark.gate_selection` (ölçüm), `python -m benchmark.export_results step13` (veriyi results/'a aktarır), `python -m benchmark.generate_reports step13`. Ayrıntı: ILERLEME.md → Adım 13, K15, Ara Değerlendirme.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_istek_dagilimi.png` | Sunulan / kapıdan geçmeyen / miss, ağaç başına | Ana sonuç (kapsam) |
| `F2_referanslar.png` | Şans, basit önbellek, kapısız, kapılı, ham komşu üst sınırı | Ana sonuç (doğruluk) |
| `F3_kapinin_etkisi.png` | Tüm hit / sunulan / geri çevrilen: dört metrik | Mekanizma |
| `F4_kapi_egrileri.png` | Ağaç başına kapı eğrileri: val ve test, seçilen noktalar | Yöntem (K15) |
| `F5_tek_ve_agac_basina_kapi.png` | Üç kapı varyantının test sonuçları | Tasarım kararı |
| `F6_sinir_ve_mesafe.png` | Karar sınırı ve centroid mesafesine göre top-1 | Tartışma |
| `F7_marj_dogruluk.png` | Centroid marjı ↔ top-1 (satır düzeyi) | Kapının neden çalıştığı |
| `F8_uc_bagimsiz_kume.png` | val / test / centroid_pool tekrarlanabilirlik | Geçerlilik / sınırlılık |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_temel_oranlar` | Hit, sunulan, kapı, miss, yönlendirici süresi |
| `T2_dogruluk_metrikleri` | Yedi metrik, üç grup |
| `T3_agac_bazinda` | Ağaç başına sonuçlar |
| `T4_tek_ve_agac_basina_kapi` | Kapı varyantları |
| `T5_uc_bagimsiz_kume` | Üç küme |
| `T6_referanslar` | Referanslar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step13_results_offline_test.csv.gz` | Her test başvurusu: karar, ağaç, hit/served, centroid, mesafe, marjlar, metrikler |
| `step13_offline_eval.json` | Test özeti ve kırılımlar |
| `step13_offline_eval_centroid_pool.json` | centroid_pool tekrarı |
| `step13_gate_selection_val.json` | val kapı eğrileri ve seçim |
| `step13_gate_single_vs_dual.json` | Kapı varyantları |
| `provenance.json` | Dosyaların kaynağı ve aktarım zamanı |
