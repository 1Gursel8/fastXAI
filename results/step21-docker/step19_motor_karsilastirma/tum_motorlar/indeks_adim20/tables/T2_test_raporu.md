<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)**

| Ağaç | Motor | leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | scipy / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ | 16 | 10,0 | 28,7 | 41,1 | 4,88× | — |
| Onay ağacı | scipy | 64 | 48,6 | 71,4 | 85,3 | 1,00× | — |
| Onay ağacı | Yalın cKDTree | 32 | 17,7 | 32,1 | 42,5 | 2,75× | — |
| Onay ağacı | Saf Python | 8 | 738,5 | 2.219,8 | 2.897,0 | 0,07× | — |
| Red ağacı | C++ | 16 | 7,8 | 20,4 | 26,9 | 6,25× | — |
| Red ağacı | scipy | 64 | 49,0 | 69,7 | 77,9 | 1,00× | — |
| Red ağacı | Yalın cKDTree | 32 | 17,8 | 30,3 | 38,6 | 2,75× | — |
| Red ağacı | Saf Python | 8 | 490,0 | 1.363,8 | 1.950,9 | 0,10× | — |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
