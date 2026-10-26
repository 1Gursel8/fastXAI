# Adım 20 sonrası — Motor karşılaştırmasının yeni indeksle tekrarı (K24): rapor çıktıları

Adım 19'un ölçümü aynen, adım 20'de seçilen eşiklerle kurulan indeksle (centroid onay 106.686, red 48.696). Adım 19'un kendi çıktıları: [`results/step19_motor_karsilastirma/`](../../step19_motor_karsilastirma/README.md). Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare step20`. Aşağıdaki açıklamalar adım 19 şablonundandır.

---

# Adım 19 — Üç yönlü KD-Tree motor karşılaştırması ve motor seçimi: rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare` (ölçüm + bu çıktılar) ya da
yalnızca görseller için `.venv/bin/python -m benchmark.generate_reports step19`. Koşullar: d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB.
**Seçim (val):** C++, `leaf_size` 16 → `config.yaml` (engine.selected,
kdtree.leaf_size). Kısa rapor: [ILERLEME.md → Adım 19](../../mdDosyalari/ILERLEME.md), kararlar: K24.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_leaf_size.png` | leaf_size ↔ tekil sorgu p50, dört motor; val (seçim) ve test | Motor ve parametre seçimi |
| `F2_motorlar_test.png` | Test sorgularında motorların birikimli dağılımı (en iyi leaf_size'lar), TreeSHAP çizgisi | Ana sonuç |
| `F3_toplu_sorgu.png` | Toplu sorguda leaf_size ↔ sorgu başına süre | Çevrimdışı yol |
| `F4_hit_miss.png` | Miss ve eşiğe uzaklık gruplarına göre sorgu süresi | Dağılımın nedeni |
| `F5_kurulum_bellek.png` | Kurulum süresi ve bellek ↔ leaf_size | Maliyet |
| `F6_api_etkisi.png` | Uçtan uca ilk yanıt: scipy ↔ C++ (ön açıklama ve senkron yol) | Kullanıcıya etkisi |
| `F7_epsilon.png` | ε-yaklaşık arama: hız ve kesin aramadan sapma | Bulgu (sistem ε = 0) |
| `F8_turlar.png` | Ölçüm turlarının dış CPU'su ve geçerliliği | Yöntem |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_secim` | Motor başına en iyi leaf_size, p50/p95/p99 (val), p99 kısıtı, seçilen |
| `T2_test_raporu` | Test: ağaç × motor p50/p95/p99, scipy'ye ve TreeSHAP'a oran |
| `T3_leaf_size` | leaf_size × motor tekil p50 (val) |
| `T4_hit_miss` | Sorgu grubu × motor p50 |
| `T5_kurulum_bellek` | Kurulum ve bellek |
| `T6_api` | Uçtan uca ilk yanıt ve önbellek aşaması |
| `T7_epsilon` | ε × motor × ağaç: hız ve sapma |
| `T8_kararlar` | Adım 19 kararları |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step19_single.csv.gz` | Her tekil sorgu: küme, tur, ağaç, motor, leaf_size, sorgu, nanosaniye |
| `step19_batch.csv` | Toplu sorgu ölçümleri |
| `step19_queries.csv.gz` | Ölçülen sorguların sonucu (centroid, eşiğe göre uzaklık) |
| `step19_build_memory.csv` | Kurulum süresi, bellek, C++ ağaç yapısı (leaf_size başına) |
| `step19_api.csv.gz` | Uçtan uca: istek × motor (yol, süre, önbellek aşaması, centroid) |
| `step19_epsilon.csv` | ε deneyi |
| `step19_engines.json` | Özet, seçim ve koşullar (turlar, geçerlilik, sürümler, git commit) |
