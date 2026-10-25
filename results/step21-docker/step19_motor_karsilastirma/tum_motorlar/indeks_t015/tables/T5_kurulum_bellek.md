<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum ve bellek (en iyi leaf_size'larda)**

| Motor | leaf_size | Kurulum, onay (ms) | Kurulum, red (ms) | Bellek, onay (MB) |
|---|---|---|---|---|
| C++ | 16 | 28,7 | 10,7 | 1,93 |
| scipy | 64 | 8,9 | 3,6 | 3,30 |
| Yalın cKDTree | 32 | 9,8 | 4,0 | 3,44 |
| Saf Python | 8 | 426,2 | 131,1 | 21,72 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
