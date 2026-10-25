<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sorgu başına süre (tekil: Python'dan tek tek çağrı; toplu: tek çağrıda bütün sorgular)**

| Ağaç | Motor | Yol | p50 (µs) | p95 (µs) | p99 (µs) | scipy tekil / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | tekil | 11,8 | 38,4 | 60,4 | 4,11× | — |
| Onay ağacı | scipy cKDTree | tekil | 48,6 | 73,6 | 90,6 | 1,00× | — |
| Onay ağacı | Saf Python | tekil | 1.167,8 | 3.624,4 | 4.892,0 | 0,04× | — |
| Onay ağacı | C++ (bu adım) | toplu | 11,3 | 11,4 | 13,5 | — | — |
| Onay ağacı | scipy cKDTree | toplu | 32,1 | 32,6 | 33,0 | — | — |
| Red ağacı | C++ (bu adım) | tekil | 8,1 | 21,6 | 29,6 | 6,06× | — |
| Red ağacı | scipy cKDTree | tekil | 49,0 | 71,2 | 82,5 | 1,00× | — |
| Red ağacı | Saf Python | tekil | 627,4 | 1.858,1 | 2.655,1 | 0,08× | — |
| Red ağacı | C++ (bu adım) | toplu | 8,6 | 8,7 | 8,9 | — | — |
| Red ağacı | scipy cKDTree | toplu | 33,0 | 33,4 | 35,5 | — | — |

*d = 10 · centroid: onay 86.169, red 34.664 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
