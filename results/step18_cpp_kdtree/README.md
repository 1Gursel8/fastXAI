# Adım 18 — C++ KD-Tree motoru ve pybind11: rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.cpp_check` (ölçüm + bu çıktılar) ya da
yalnızca görseller için `.venv/bin/python -m benchmark.generate_reports step18`. Koşullar: d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB.
Kısa rapor: [ILERLEME.md → Adım 18](../../mdDosyalari/ILERLEME.md), kararlar: K22. Tam üç yönlü motor
karşılaştırması (p50/p95/p99, `leaf_size` taraması, `engine.selected`) adım 19'da.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_cagri_yolu.png` | Router → Python sarmalayıcı → pybind11 → C++ ağaç; derleme ve yedek yol | Yöntem / mimari |
| `F2_parite.png` | val + test sorgularında üç motorun oracle ile bit düzeyinde uyumu | Doğrulama: spec'in parite şartı |
| `F3_derleme_bayragi.png` | -ffp-contract=off ↔ derleyici varsayılanı ↔ fast: mesafesi farklı çıkan sorgular | Bulgu: neden bu bayrak |
| `F4_tekil_sorgu.png` | Tekil sorgu süresinin birikimli dağılımı, üç motor, TreeSHAP çizgisi | İlk hız ölçümü |
| `F5_tekil_toplu.png` | Tekil ↔ toplu sorguda sorgu başına süre | Çağrı ek yükü |
| `F6_kurulum_bellek.png` | Kurulum süresi ve ağaç başına bellek | Maliyet |
| `F7_turlar.png` | Tur başına p50 ve dış CPU | Ölçüm tutarlılığı |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_parite` | Küme × ağaç: motor başına aynı indeks / aynı mesafe / n |
| `T2_derleme_bayragi` | Bayrak × ağaç: indeks, mesafe, hit farkı |
| `T3_gecikme` | p50 / p95 / p99, scipy'ye ve TreeSHAP'a oran |
| `T4_kurulum_bellek` | Kurulum süresi, bellek, düğüm sayısı, derinlik |
| `T5_cevrimdisi_uyum` | Çevrimdışı değerlendirme: C++ = scipy (aynı süreç), C++ = adım 13 dosyası |
| `T6_derleme_ayarlari` | Derleme bayrakları ve nedenleri |
| `T7_kararlar` | Adım 18 kararları |
| `T8_hata_kaydi` | Bulunan ve düzeltilen sorunlar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step18_parity.csv.gz` | Her sorgu: küme, ağaç, motor başına indeks ve kareli mesafe (saf Python'da −2 = ölçülmedi) |
| `step18_fp_contract.csv` | Bayrak × ağaç: farklı çıkan sorgu sayıları, en büyük fark |
| `step18_latency.csv.gz` | Her ölçüm: tur, ağaç, motor, yol, nanosaniye, sorgu sayısı |
| `step18_build_memory.csv` | Kurulum süreleri (tekrarlı), bellek, ağaç yapısı |
| `step18_offline_parity.csv` | Çevrimdışı değerlendirme sütun sütun eşitlik |
| `step18_cpp.json` | Özet ve koşullar (derleyici, bayraklar, sürümler, turlar ve dış CPU, git commit) |
