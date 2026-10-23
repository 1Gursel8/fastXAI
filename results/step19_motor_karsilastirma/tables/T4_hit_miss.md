<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar**

| Sorgu grubu | Pay | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|---|
| miss (eşik içinde centroid yok) | %0,5 | 8,9 | 21,6 | 16,2 | 884,2 |
| hit, uzaklık < %25 eşik | %7,0 | 2,4 | 40,5 | 11,0 | 107,6 |
| %25–50 | %70,9 | 6,2 | 45,7 | 14,5 | 362,9 |
| %50–75 | %19,5 | 10,1 | 48,4 | 17,6 | 646,1 |
| %75–100 | %2,1 | 10,5 | 46,6 | 18,2 | 512,8 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
