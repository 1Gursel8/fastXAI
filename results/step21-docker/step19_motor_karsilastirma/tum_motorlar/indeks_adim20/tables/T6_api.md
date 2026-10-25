<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %100,0**

| Yol | Motor | İstek | p50 (ms) | p95 (ms) | p99 (ms) | Önbellek aşaması medyan (µs) |
|---|---|---|---|---|---|---|
| Önbellekten sunulan (ön açıklama) | scipy | 2.252 | 0,343 | 0,437 | 0,539 | 96,0 |
| Önbellekten sunulan (ön açıklama) | C++ | 2.252 | 0,267 | 0,337 | 0,402 | 21,0 |
| Sunulamayan (senkron TreeSHAP) | scipy | 1.748 | 2,235 | 2,371 | 2,791 | 88,0 |
| Sunulamayan (senkron TreeSHAP) | C++ | 1.748 | 2,158 | 2,281 | 2,855 | 22,0 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
