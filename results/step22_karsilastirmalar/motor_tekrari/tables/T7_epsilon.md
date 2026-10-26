<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama: hız ve kesin aramadan sapma (test)**

| Motor | Ağaç | ε | p50 (µs) | Centroid değişti | Sunulma değişti | Gösterilen ana neden değişti | En büyük mesafe oranı (≤ (1+ε)²) |
|---|---|---|---|---|---|---|---|
| C++ | Onay ağacı | 0,00 | 2,8 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,10 | 2,5 | %0,0 | %0,0 | 1 | 1,02 |
| C++ | Onay ağacı | 0,25 | 2,2 | %0,3 | %0,1 | 4 | 1,30 |
| C++ | Onay ağacı | 0,50 | 2,0 | %1,3 | %0,4 | 14 | 1,49 |
| C++ | Onay ağacı | 1,00 | 1,7 | %5,7 | %1,5 | 45 | 2,89 |
| scipy | Onay ağacı | 0,00 | 36,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,10 | 35,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,25 | 34,1 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,50 | 33,3 | %0,1 | %0,0 | 1 | 1,30 |
| scipy | Onay ağacı | 1,00 | 32,0 | %1,3 | %0,4 | 13 | 1,66 |
| C++ | Red ağacı | 0,00 | 2,8 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,10 | 2,5 | %0,0 | %0,0 | 0 | 1,13 |
| C++ | Red ağacı | 0,25 | 2,3 | %0,4 | %0,0 | 5 | 1,49 |
| C++ | Red ağacı | 0,50 | 2,0 | %1,9 | %0,3 | 17 | 1,73 |
| C++ | Red ağacı | 1,00 | 1,8 | %6,0 | %0,9 | 61 | 2,61 |
| scipy | Red ağacı | 0,00 | 35,1 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,10 | 34,3 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,25 | 33,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,50 | 32,3 | %0,1 | %0,0 | 1 | 1,30 |
| scipy | Red ağacı | 1,00 | 31,5 | %1,8 | %0,3 | 17 | 1,65 |

*d = 6 · centroid: onay 106.686, red 48.696 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
