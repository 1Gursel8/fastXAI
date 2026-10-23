<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum ve bellek (en iyi leaf_size'larda)**

| Motor | leaf_size | Kurulum, onay (ms) | Kurulum, red (ms) | Bellek, onay (MB) |
|---|---|---|---|---|
| C++ | 32 | 26,3 | 10,1 | 1,44 |
| scipy | 64 | 8,5 | 3,1 | 3,06 |
| Yalın cKDTree | 64 | 8,1 | 3,0 | 3,04 |
| Saf Python | 8 | 390,0 | 132,9 | 23,22 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
