<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum süresi, bellek ve ağaç yapısı**

| Ağaç | Motor | Kurulum (ms) | Bellek, RSS (MB) | Bellek, ağacın saydığı (MB) | Düğüm | Derinlik |
|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | 26,3 | 1,81 | 1,89 | 4.095 | 12 |
| Onay ağacı | scipy cKDTree | 8,5 | 3,46 | — | — | — |
| Onay ağacı | Saf Python | 331,5 | 20,11 | — | — | — |
| Red ağacı | C++ (bu adım) | 10,1 | 0,73 | 0,85 | 1.829 | 11 |
| Red ağacı | scipy cKDTree | 3,4 | 1,51 | — | — | — |
| Red ağacı | Saf Python | 112,0 | 9,08 | — | — | — |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB*
