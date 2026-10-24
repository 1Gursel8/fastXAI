<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)**

| Ağaç | Motor | leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | scipy / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ | 32 | 10,4 | 30,7 | 44,5 | 4,77× | 201× |
| Onay ağacı | scipy | 64 | 49,7 | 77,4 | 92,6 | 1,00× | 42× |
| Onay ağacı | Yalın cKDTree | 32 | 18,1 | 35,8 | 47,8 | 2,74× | 115× |
| Onay ağacı | Saf Python | 8 | 726,6 | 2.207,5 | 2.524,1 | 0,07× | 3× |
| Red ağacı | C++ | 32 | 8,4 | 21,9 | 29,3 | 5,92× | 250× |
| Red ağacı | scipy | 64 | 49,5 | 73,0 | 82,6 | 1,00× | 42× |
| Red ağacı | Yalın cKDTree | 32 | 17,8 | 32,3 | 42,8 | 2,78× | 118× |
| Red ağacı | Saf Python | 8 | 545,1 | 1.545,8 | 2.206,4 | 0,09× | 4× |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
