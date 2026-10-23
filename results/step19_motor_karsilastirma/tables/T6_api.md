<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %100,0**

| Yol | Motor | İstek | p50 (ms) | p95 (ms) | p99 (ms) | Önbellek aşaması
medyan (µs) |
|---|---|---|---|---|---|---|
| Önbellekten sunulan (ön açıklama) | scipy | 1.870 | 0,319 | 0,439 | 0,587 | 81,0 |
| Önbellekten sunulan (ön açıklama) | C++ | 1.870 | 0,253 | 0,345 | 0,456 | 14,0 |
| Sunulamayan (senkron TreeSHAP) | scipy | 2.130 | 2,271 | 2,475 | 2,672 | 87,0 |
| Sunulamayan (senkron TreeSHAP) | C++ | 2.130 | 2,196 | 2,379 | 2,679 | 16,0 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
