<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %100,0**

| Yol | Motor | İstek | p50 (ms) | p95 (ms) | p99 (ms) | Önbellek aşaması medyan (µs) |
|---|---|---|---|---|---|---|
| Önbellekten sunulan (ön açıklama) | scipy | 2.252 | 0,338 | 0,436 | 0,505 | 98,0 |
| Önbellekten sunulan (ön açıklama) | C++ | 2.252 | 0,261 | 0,470 | 0,513 | 18,0 |
| Sunulamayan (senkron TreeSHAP) | scipy | 1.748 | 2,309 | 2,562 | 2,778 | 88,0 |
| Sunulamayan (senkron TreeSHAP) | C++ | 1.748 | 2,234 | 2,470 | 2,735 | 19,0 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
