<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum ve bellek (en iyi leaf_size'larda)**

| Motor | leaf_size | Kurulum, onay (ms) | Kurulum, red (ms) | Bellek, onay (MB) |
|---|---|---|---|---|
| C++ | 32 | 65,5 | 22,6 | 4,08 |
| scipy | 64 | 20,5 | 7,1 | 7,65 |
| Yalın cKDTree | 32 | 22,3 | 7,8 | 7,99 |
| Saf Python | 8 | 1.288,8 | 336,6 | 50,30 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
