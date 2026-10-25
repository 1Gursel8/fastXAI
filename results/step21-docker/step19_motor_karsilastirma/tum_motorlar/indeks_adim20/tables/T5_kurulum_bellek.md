<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kurulum ve bellek (en iyi leaf_size'larda)**

| Motor | leaf_size | Kurulum, onay (ms) | Kurulum, red (ms) | Bellek, onay (MB) |
|---|---|---|---|---|
| C++ | 16 | 73,5 | 25,0 | 4,51 |
| scipy | 64 | 23,0 | 8,2 | 7,65 |
| Yalın cKDTree | 32 | 25,2 | 9,1 | 8,02 |
| Saf Python | 8 | 1.614,4 | 367,0 | 49,78 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
