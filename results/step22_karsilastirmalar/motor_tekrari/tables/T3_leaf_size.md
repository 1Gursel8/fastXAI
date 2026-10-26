<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte**

| leaf_size | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|
| 1 | 5,1 | 47,8 | 14,8 | — |
| 2 | 4,4 | 43,5 | 13,5 | — |
| 4 | 3,5 | 39,8 | 12,6 | — |
| 8 | 3,2 | 37,6 | 11,9 | 138,4 |
| 16 | 2,9 | 36,2 | 11,5 | — |
| 32 | 3,0 | 35,4 | 11,3 | 227,1 |
| 64 | 3,2 | 35,5 | 11,5 | — |
| 128 | 3,8 | 36,0 | 11,9 | 420,1 |
| 256 | 4,7 | 37,7 | 12,7 | — |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
