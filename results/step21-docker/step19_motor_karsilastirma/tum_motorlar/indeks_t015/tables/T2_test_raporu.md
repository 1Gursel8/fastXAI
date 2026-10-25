<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)**

| Ağaç | Motor | leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | scipy / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ | 16 | 7,1 | 22,8 | 33,5 | 6,70× | — |
| Onay ağacı | scipy | 64 | 47,7 | 65,2 | 77,2 | 1,00× | — |
| Onay ağacı | Yalın cKDTree | 32 | 16,2 | 27,3 | 35,1 | 2,94× | — |
| Onay ağacı | Saf Python | 8 | 425,2 | 1.263,9 | 1.846,7 | 0,11× | — |
| Red ağacı | C++ | 16 | 5,6 | 16,3 | 24,0 | 7,67× | — |
| Red ağacı | scipy | 64 | 43,2 | 56,1 | 65,6 | 1,00× | — |
| Red ağacı | Yalın cKDTree | 32 | 14,6 | 22,7 | 29,1 | 2,95× | — |
| Red ağacı | Saf Python | 8 | 295,9 | 935,9 | 1.475,1 | 0,15× | — |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
