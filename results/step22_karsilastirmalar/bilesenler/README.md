# Adım 22 — Bileşen taramaları (çevrimdışı, val)

Her bileşen seçeneği temel yapılandırmadan (d 10, ölçek 0,5, havuz yok, sınır kapısı kapalı) yalnızca bir etkende ayrılır; her kolda eşik ağaç başına aranır (kaba ızgara + golden-section, D1), kapı Wilson kuralıyla (K27 #2) seçilir. Seçim val'de; test kullanılmaz. Üretim: `benchmark.ablation phase1`, `benchmark.ideal_selection phase2`, görseller `benchmark.generate_reports step22`.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_kollar_kapsam.png` | Her kolun kapsamı (bootstrap %95 GA) ve kritik tutarsızlığı |
| `F2_agac_basina.png` | Ağaç başına kapsam, tutarsızlık ve Wilson üst sınırı |
| `F3_kapsam_maliyet.png` | Kapsam ↔ indeks belleği ve tekil sorgu p99 |
| `F4_d_taramasi.png` | Boyut d: kapsam, top-1 / ilk-3, centroid sayısı |
| `F5_kumeleme_olcegi.png` | Kümeleme ölçeği: kapsam ve bellek (eşikle birlikte) |
| `F6_esik_arama_izleri.png` | Eşik arama izleri (ızgara + golden-section) |
| `F7_guvenlik_payi.png` | Kapı kuralları: pay yok / sabit pay / Wilson |
| `F8_sabit_esik_karsilastirma.png` | Kol başına eşik araması ↔ adım 20 eşikleri sabit |
| `F9_sinir_bandi.png` | Sınıra-yakınlık kapısı: yakın / uzak grupta kapsam ve tutarsızlık |
| `F10_birlesimler.png` | İkinci aşama birleşimleri: ölçülen ↔ toplanır artış |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kollar_ozet` | Bütün kollar: kapsam, GA, doğruluk metrikleri, maliyet |
| `T2_agac_basina` | Ağaç başına eşik, kapı, kapsam, tutarsızlık, Wilson üst sınırı |
| `T3_kurulum` | Kurulum: nokta, sıkıştırma, süreler, centroid–karar tutarlılığı |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_arms.csv` | Kol × alt küme (toplam, onay, red, sınıra yakın, uzak) özet satırları |
| `step22_arms.json` | Koşullar + her kolun tam sonucu (arama özetleri dahil) |
| `step22_golden_trace.csv` | Golden-section değerlendirmeleri (x, kayıp, aralık) |
| `step22_threshold_evals.csv.gz` | Her denenen eşikte ağaç: centroid, hit, kapı, kapsam, süre |
| `step22_queries_val.csv.gz` | Kol × val sorgusu: hit, sunuldu, top-1, uzaklık, marj, ilk-3, kosinüs |
