<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama: hız ve kesin aramadan sapma (test)**

| Motor | Ağaç | ε | p50 (µs) | Centroid değişti | Sunulma değişti | Gösterilen ana neden değişti | En büyük mesafe oranı (≤ (1+ε)²) |
|---|---|---|---|---|---|---|---|
| C++ | Onay ağacı | 0,00 | 7,3 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,10 | 6,5 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,25 | 5,0 | %0,0 | %0,0 | 0 | 1,06 |
| C++ | Onay ağacı | 0,50 | 4,0 | %0,7 | %0,4 | 1 | 1,43 |
| C++ | Onay ağacı | 1,00 | 2,9 | %4,7 | %2,1 | 7 | 2,54 |
| scipy | Onay ağacı | 0,00 | 49,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,10 | 46,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,25 | 44,0 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,50 | 41,7 | %0,0 | %0,0 | 1 | 1,05 |
| scipy | Onay ağacı | 1,00 | 38,5 | %1,4 | %0,7 | 1 | 1,52 |
| C++ | Red ağacı | 0,00 | 5,4 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,10 | 4,8 | %0,0 | %0,0 | 0 | 1,02 |
| C++ | Red ağacı | 0,25 | 4,0 | %0,1 | %0,0 | 0 | 1,20 |
| C++ | Red ağacı | 0,50 | 3,3 | %0,9 | %0,5 | 3 | 1,75 |
| C++ | Red ağacı | 1,00 | 2,5 | %4,7 | %2,2 | 23 | 2,45 |
| scipy | Red ağacı | 0,00 | 43,5 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,10 | 42,3 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,25 | 40,8 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,50 | 39,2 | %0,1 | %0,0 | 0 | 1,10 |
| scipy | Red ağacı | 1,00 | 37,2 | %1,2 | %0,6 | 7 | 2,00 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
