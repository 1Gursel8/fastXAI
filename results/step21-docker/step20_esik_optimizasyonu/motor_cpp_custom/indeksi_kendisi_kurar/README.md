# Adım 20 — Golden-section eşik optimizasyonu (C++): rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.threshold_search` (ölçüm, ~45 dk) ve
`.venv/bin/python -m benchmark.generate_reports step20` (yalnızca görseller). Koşullar: val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB.
**Seçim (val):** onay T = 0,0793 (kapı 0,74), red
T = 0,0923 (kapı 0,85) → `config.yaml` (kdtree.dual_threshold,
threshold_normalized_accept/reject; cache.margin_gate_accept/reject). Kısa rapor:
[ILERLEME.md → Adım 20](../../mdDosyalari/ILERLEME.md), kararlar: K25.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_kayip_egrisi.png` | Eşik ↔ kapsam (aynı doğrulukta), ızgara ve golden-section'ın denediği noktalar | Ana sonuç |
| `F2_golden_yakinsama.png` | Denenen eşik ve aralık genişliği ↔ değerlendirme sırası | Yöntem |
| `F3_esik_bilesenleri.png` | Eşik ↔ hit, seçilen kapı, hit'lerde top-1, centroid–karar tutarlılığı | Mekanizma |
| `F4_sabit_indeks.png` | Yeniden kurma ↔ sabit indeks: kazancın kaynağı | Mekanizma |
| `F5_spec_kaybi.png` | Spec kaybı ↔ hedefli kapsam kaybı ve seçtikleri eşikler | Kayıp tanımının gerekçesi |
| `F6_kapsam_tutarsizlik.png` | Birkaç eşikte kapı eğrisi (kapsam ↔ kritik tutarsızlık) | Mekanizma |
| `F7_once_sonra.png` | Önce ↔ sonra, val ve test (kapsam, kritik tutarsızlık) | Ana sonuç |
| `F8_ortak_esik.png` | Ağaç başına eşik ↔ tek ortak eşik | Tasarım kararı |
| `F9_maliyet.png` | Eşik ↔ centroid sayısı, bellek, kurulum süresi | Maliyet |
| `F10_motor_tekrari.png` | leaf_size ↔ tekil p50, eski ve yeni indeks (K24 tekrarı) | Motor seçiminin sağlaması |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_secim` | Ağaç başına seçilen eşik, iterasyon, kapı, kapsam; ızgaranın en iyisiyle fark; Python yedeği paritesi |
| `T2_izgara` | Eşik ızgarası: centroid, hit, kapı, kapsam (iki ağaç) |
| `T3_once_sonra` | Önce ↔ sonra: val ve test |
| `T4_ortak_esik` | Ağaç başına ↔ ortak eşik |
| `T5_spec_kaybi` | Spec kaybının seçeceği eşik ↔ hedefli kayıp |
| `T6_sabit_indeks` | Yeniden kurma ↔ sabit indeks; ızgarada yerel tepe sayısı (tek-modluluk) |
| `T7_kararlar` | Adım 20 kararları |
| `T8_hata_kaydi` | Adım 20'de bulunan ve düzeltilen sorunlar |
| `T9_guven_araliklari` | Kapsam ve kritik tutarsızlık, %95 güven aralıklarıyla (önce ↔ sonra, val ve test) |
| `T10_dinamik_yol` | `dynamic_threshold: true` yolu ölçümle aynı sonucu veriyor mu? |
| `T11_motor_tekrari` | K24 tekrarı: yeni indeksle motor seçimi (adım 19 ↔ yeni) |

`motor_tekrari/` alt klasörü: adım 19'un motor ölçümü yeni indeksle (kendi `data/`, `figures/`, `tables/`, README'si).

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step20_threshold_grid.csv` | Her kayıp değerlendirmesi × ağaç: deney (`tag`: grid / golden / fixed_grid / fixed_golden), T, centroid, hit, kapı, kapsam, tutarsızlık, RMSE, süre, bellek |
| `step20_gate_curves.csv.gz` | Her değerlendirmede kapı ızgarası (g → kapsam, tutarsızlık) |
| `step20_golden_trace.csv` | Golden-section'ın her değerlendirmesi: sıra, iterasyon, T, kayıp, aralık [a, b] |
| `step20_before_after.csv` | Önce ↔ sonra, val ve test, ağaç ve toplam |
| `step20_threshold.json` | Özet, aramalar, ızgara özetleri, seçim, config değerleri ve koşullar (git commit, derleyici) |
| `step20_dynamic_check.json` | `dynamic_threshold` yolunun gerçek veride denetimi (`threshold_search dynamic_check`) |
