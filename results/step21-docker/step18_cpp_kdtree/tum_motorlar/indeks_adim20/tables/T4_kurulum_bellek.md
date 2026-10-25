<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum süresi, bellek ve ağaç yapısı**

| Ağaç | Motor | Kurulum (ms) | Bellek, RSS (MB) | Bellek, ağacın saydığı (MB) | Düğüm | Derinlik |
|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | 69,5 | 4,28 | 4,36 | 8.191 | 13 |
| Onay ağacı | scipy cKDTree | 24,7 | 7,91 | — | — | — |
| Onay ağacı | Saf Python | 1.479,1 | 43,87 | — | — | — |
| Red ağacı | C++ (bu adım) | 23,2 | 1,75 | 1,75 | 4.095 | 12 |
| Red ağacı | scipy cKDTree | 9,1 | 3,19 | — | — | — |
| Red ağacı | Saf Python | 325,4 | 17,87 | — | — | — |

*d = 10 · centroid: onay 86.169, red 34.664 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
