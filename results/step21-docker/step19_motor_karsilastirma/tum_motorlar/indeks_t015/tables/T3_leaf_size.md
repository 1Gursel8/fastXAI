<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte**

| leaf_size | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|
| 1 | 9,8 | 79,3 | 25,4 | — |
| 2 | 7,8 | 67,7 | 22,2 | — |
| 4 | 6,8 | 58,0 | 19,4 | — |
| 8 | 6,3 | 51,3 | 17,2 | 329,0 |
| 16 | 6,2 | 47,7 | 15,9 | — |
| 32 | 6,3 | 45,6 | 15,2 | 456,3 |
| 64 | 6,5 | 45,1 | 15,4 | — |
| 128 | 7,1 | 45,2 | 15,2 | 680,0 |
| 256 | 8,5 | 46,9 | 16,4 | — |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
