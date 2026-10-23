<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sorgu başına süre (tekil: Python'dan tek tek çağrı; toplu: tek çağrıda bütün sorgular)**

| Ağaç | Motor | Yol | p50 (µs) | p95 (µs) | p99 (µs) | scipy tekil /
bu (p50) | TreeSHAP /
bu (p50) |
|---|---|---|---|---|---|---|---|
| Onay ağacı | C++ (bu adım) | tekil | 8,9 | 34,1 | 59,5 | 5,90× | 236× |
| Onay ağacı | scipy cKDTree | tekil | 52,4 | 99,8 | 270,8 | 1,00× | 40× |
| Onay ağacı | Saf Python | tekil | 653,1 | 2.311,8 | 3.662,2 | 0,08× | 3× |
| Onay ağacı | C++ (bu adım) | toplu | 8,4 | 8,6 | 8,6 | — | 249× |
| Onay ağacı | scipy cKDTree | toplu | 36,8 | 39,8 | 41,6 | — | 57× |
| Red ağacı | C++ (bu adım) | tekil | 5,7 | 17,1 | 25,0 | 7,88× | 369× |
| Red ağacı | scipy cKDTree | tekil | 44,6 | 60,0 | 72,2 | 1,00× | 47× |
| Red ağacı | Saf Python | tekil | 438,6 | 1.465,7 | 2.041,7 | 0,10× | 5× |
| Red ağacı | C++ (bu adım) | toplu | 6,2 | 6,3 | 7,2 | — | 338× |
| Red ağacı | scipy cKDTree | toplu | 31,0 | 33,9 | 39,7 | — | 67× |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB*
