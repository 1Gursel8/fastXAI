<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte**

| leaf_size | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|
| 1 | 10,7 | 82,2 | 25,8 | — |
| 2 | 8,7 | 70,3 | 22,2 | — |
| 4 | 7,6 | 59,6 | 19,3 | — |
| 8 | 6,8 | 52,8 | 16,9 | 390,4 |
| 16 | 6,4 | 48,3 | 15,5 | — |
| 32 | 6,4 | 46,4 | 14,8 | 530,9 |
| 64 | 6,4 | 45,9 | 14,7 | — |
| 128 | 6,8 | 46,9 | 15,1 | 791,0 |
| 256 | 8,0 | 49,0 | 16,5 | — |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
