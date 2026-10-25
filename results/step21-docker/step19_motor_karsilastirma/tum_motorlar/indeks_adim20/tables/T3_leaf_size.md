<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte**

| leaf_size | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|
| 1 | 13,9 | 82,2 | 30,5 | — |
| 2 | 11,3 | 70,9 | 26,2 | — |
| 4 | 9,7 | 61,5 | 22,6 | — |
| 8 | 8,9 | 55,2 | 20,0 | 575,9 |
| 16 | 8,7 | 51,3 | 18,5 | — |
| 32 | 9,0 | 49,2 | 17,8 | 801,5 |
| 64 | 9,6 | 49,0 | 17,9 | — |
| 128 | 11,2 | 49,2 | 18,6 | 1.322,1 |
| 256 | 13,6 | 51,9 | 20,1 | — |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
