<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar**

| Sorgu grubu | Pay | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|---|
| miss (eşik içinde centroid yok) | %9,7 | 10,8 | 23,4 | 17,6 | 591,3 |
| hit, uzaklık < %25 eşik | %2,3 | 3,3 | 46,4 | 13,6 | 217,0 |
| %25–50 | %33,2 | 6,1 | 50,0 | 16,5 | 364,6 |
| %50–75 | %37,7 | 9,9 | 50,9 | 18,5 | 690,9 |
| %75–100 | %17,1 | 12,3 | 48,1 | 19,5 | 917,5 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
