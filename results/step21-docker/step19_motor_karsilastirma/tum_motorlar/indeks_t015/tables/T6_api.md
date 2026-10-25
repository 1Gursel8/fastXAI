<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %100,0**

| Yol | Motor | İstek | p50 (ms) | p95 (ms) | p99 (ms) | Önbellek aşaması medyan (µs) |
|---|---|---|---|---|---|---|
| Önbellekten sunulan (ön açıklama) | scipy | 1.870 | 0,334 | 0,410 | 0,528 | 85,0 |
| Önbellekten sunulan (ön açıklama) | C++ | 1.870 | 0,266 | 0,326 | 0,419 | 16,0 |
| Sunulamayan (senkron TreeSHAP) | scipy | 2.130 | 2,235 | 2,358 | 2,670 | 89,0 |
| Sunulamayan (senkron TreeSHAP) | C++ | 2.130 | 2,151 | 2,255 | 2,492 | 18,0 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
