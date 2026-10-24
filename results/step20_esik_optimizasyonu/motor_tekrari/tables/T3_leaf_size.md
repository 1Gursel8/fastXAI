<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte**

| leaf_size | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|
| 1 | 15,3 | 86,6 | 32,0 | — |
| 2 | 12,6 | 74,1 | 27,5 | — |
| 4 | 10,8 | 64,0 | 23,4 | — |
| 8 | 9,6 | 56,6 | 20,7 | 622,9 |
| 16 | 9,3 | 52,7 | 19,0 | — |
| 32 | 9,1 | 50,6 | 18,2 | 905,7 |
| 64 | 9,7 | 50,6 | 18,4 | — |
| 128 | 11,2 | 51,7 | 19,2 | 1.488,7 |
| 256 | 13,5 | 55,5 | 21,7 | — |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
