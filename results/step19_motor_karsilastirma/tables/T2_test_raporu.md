<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)**

| Ağaç | Motor | leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | scipy / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ | 32 | 7,3 | 23,8 | 35,8 | 6,70× | 285× |
| Onay ağacı | scipy | 64 | 49,1 | 71,2 | 85,6 | 1,00× | 43× |
| Onay ağacı | Yalın cKDTree | 64 | 16,1 | 30,3 | 39,3 | 3,05× | 130× |
| Onay ağacı | Saf Python | 8 | 447,2 | 1.356,8 | 1.952,6 | 0,11× | 5× |
| Red ağacı | C++ | 32 | 5,8 | 17,5 | 25,8 | 7,52× | 361× |
| Red ağacı | scipy | 64 | 43,5 | 59,8 | 72,0 | 1,00× | 48× |
| Red ağacı | Yalın cKDTree | 64 | 14,0 | 24,0 | 31,2 | 3,12× | 150× |
| Red ağacı | Saf Python | 8 | 353,1 | 1.102,5 | 1.714,5 | 0,12× | 6× |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
