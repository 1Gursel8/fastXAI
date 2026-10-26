<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum ve bellek (en iyi leaf_size'larda)**

| Motor | leaf_size | Kurulum, onay (ms) | Kurulum, red (ms) | Bellek, onay (MB) |
|---|---|---|---|---|
| C++ | 16 | 83,5 | 33,1 | 3,74 |
| scipy | 32 | 34,0 | 14,3 | 6,44 |
| Yalın cKDTree | 32 | 34,8 | 14,3 | 6,51 |
| Saf Python | 8 | 1.114,7 | 387,0 | 42,91 |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
