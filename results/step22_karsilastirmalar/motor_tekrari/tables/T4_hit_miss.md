<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar**

| Sorgu grubu | Pay | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|---|
| miss (eşik içinde centroid yok) | %0,4 | 4,4 | 18,4 | 12,8 | 188,9 |
| hit, uzaklık < %25 eşik | %41,5 | 2,4 | 34,7 | 10,7 | 102,5 |
| %25–50 | %49,0 | 3,2 | 36,5 | 11,8 | 156,9 |
| %50–75 | %8,2 | 3,7 | 36,2 | 12,2 | 215,5 |
| %75–100 | %1,0 | 4,5 | 35,0 | 13,2 | 277,1 |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
