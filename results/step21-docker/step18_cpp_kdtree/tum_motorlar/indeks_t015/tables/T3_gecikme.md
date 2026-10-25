<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sorgu başına süre (tekil: Python'dan tek tek çağrı; toplu: tek çağrıda bütün sorgular)**

| Ağaç | Motor | Yol | p50 (µs) | p95 (µs) | p99 (µs) | scipy tekil / bu (p50) | TreeSHAP / bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | tekil | 8,8 | 33,4 | 55,0 | 5,53× | — |
| Onay ağacı | scipy cKDTree | tekil | 48,9 | 67,7 | 82,3 | 1,00× | — |
| Onay ağacı | Saf Python | tekil | 591,8 | 2.112,1 | 3.083,1 | 0,08× | — |
| Onay ağacı | C++ (bu adım) | toplu | 8,2 | 8,3 | 8,4 | — | — |
| Onay ağacı | scipy cKDTree | toplu | 32,9 | 34,5 | 38,0 | — | — |
| Red ağacı | C++ (bu adım) | tekil | 5,6 | 17,0 | 24,2 | 7,81× | — |
| Red ağacı | scipy cKDTree | tekil | 43,9 | 57,3 | 66,8 | 1,00× | — |
| Red ağacı | Saf Python | tekil | 364,2 | 1.211,0 | 1.729,7 | 0,12× | — |
| Red ağacı | C++ (bu adım) | toplu | 6,0 | 6,1 | 6,3 | — | — |
| Red ağacı | scipy cKDTree | toplu | 28,5 | 29,1 | 32,0 | — | — |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
