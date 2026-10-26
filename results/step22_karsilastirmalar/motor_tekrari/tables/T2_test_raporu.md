<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)**

| Ağaç | Motor | leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | scipy / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ | 16 | 2,8 | 7,0 | 10,0 | 12,61× | 739× |
| Onay ağacı | scipy | 32 | 35,8 | 43,2 | 46,8 | 1,00× | 59× |
| Onay ağacı | Yalın cKDTree | 32 | 11,3 | 15,8 | 18,8 | 3,15× | 185× |
| Onay ağacı | Saf Python | 8 | 148,4 | 424,8 | 590,4 | 0,24× | 14× |
| Red ağacı | C++ | 16 | 2,9 | 6,6 | 9,3 | 12,35× | 728× |
| Red ağacı | scipy | 32 | 35,5 | 42,2 | 46,4 | 1,00× | 59× |
| Red ağacı | Yalın cKDTree | 32 | 11,2 | 15,5 | 18,3 | 3,16× | 186× |
| Red ağacı | Saf Python | 8 | 116,6 | 297,3 | 429,9 | 0,30× | 18× |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
