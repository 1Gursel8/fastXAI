<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar**

| Sorgu grubu | Pay | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|---|
| miss (eşik içinde centroid yok) | %0,5 | 8,3 | 21,8 | 15,6 | 755,1 |
| hit, uzaklık < %25 eşik | %7,0 | 2,4 | 40,8 | 12,3 | 92,7 |
| %25–50 | %70,9 | 6,0 | 45,1 | 15,2 | 318,9 |
| %50–75 | %19,5 | 9,7 | 47,2 | 17,4 | 577,5 |
| %75–100 | %2,1 | 10,4 | 45,4 | 17,5 | 465,3 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
