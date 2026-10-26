<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %100,0**

| Yol | Motor | İstek | p50 (ms) | p95 (ms) | p99 (ms) | Önbellek aşaması medyan (µs) |
|---|---|---|---|---|---|---|
| Önbellekten sunulan (ön açıklama) | scipy | 3.276 | 0,280 | 0,329 | 0,433 | 54,0 |
| Önbellekten sunulan (ön açıklama) | C++ | 3.276 | 0,234 | 0,275 | 0,348 | 8,0 |
| Sunulamayan (senkron TreeSHAP) | scipy | 724 | 2,258 | 2,354 | 3,210 | 56,0 |
| Sunulamayan (senkron TreeSHAP) | C++ | 724 | 2,207 | 2,305 | 3,134 | 8,0 |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
