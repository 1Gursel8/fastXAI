<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum süresi, bellek ve ağaç yapısı**

| Ağaç | Motor | Kurulum (ms) | Bellek, RSS (MB) | Bellek, ağacın saydığı (MB) | Düğüm | Derinlik |
|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | 26,7 | 1,88 | 1,89 | 4.095 | 12 |
| Onay ağacı | scipy cKDTree | 9,6 | 3,42 | — | — | — |
| Onay ağacı | Saf Python | 393,3 | 19,12 | — | — | — |
| Red ağacı | C++ (bu adım) | 10,2 | 0,84 | 0,85 | 1.829 | 11 |
| Red ağacı | scipy cKDTree | 4,0 | 1,54 | — | — | — |
| Red ağacı | Saf Python | 114,2 | 8,63 | — | — | — |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
