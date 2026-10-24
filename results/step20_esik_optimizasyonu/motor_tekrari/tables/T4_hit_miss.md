<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar**

| Sorgu grubu | Pay | C++ | scipy | Yalın cKDTree | Saf Python |
|---|---|---|---|---|---|
| miss (eşik içinde centroid yok) | %9,7 | 11,5 | 23,6 | 18,2 | 644,6 |
| hit, uzaklık < %25 eşik | %2,3 | 3,6 | 46,5 | 12,8 | 246,1 |
| %25–50 | %33,2 | 6,4 | 50,8 | 16,3 | 389,6 |
| %50–75 | %37,7 | 10,5 | 52,1 | 18,9 | 717,1 |
| %75–100 | %17,1 | 13,0 | 48,9 | 20,4 | 915,4 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
