<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama: hız ve kesin aramadan sapma (test)**

| Motor | Ağaç | ε | p50 (µs) | Centroid değişti | Sunulma değişti | Gösterilen ana neden değişti | En büyük mesafe oranı (≤ (1+ε)²) |
|---|---|---|---|---|---|---|---|
| C++ | Onay ağacı | 0,00 | 10,0 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,10 | 8,6 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,25 | 7,1 | %0,2 | %0,0 | 1 | 1,13 |
| C++ | Onay ağacı | 0,50 | 5,5 | %1,0 | %0,4 | 4 | 1,52 |
| C++ | Onay ağacı | 1,00 | 4,2 | %4,3 | %2,0 | 23 | 2,83 |
| scipy | Onay ağacı | 0,00 | 49,5 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,10 | 47,1 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,25 | 44,4 | %0,1 | %0,1 | 0 | 1,07 |
| scipy | Onay ağacı | 0,50 | 41,9 | %0,6 | %0,3 | 2 | 1,23 |
| scipy | Onay ağacı | 1,00 | 39,5 | %3,1 | %1,5 | 8 | 2,09 |
| C++ | Red ağacı | 0,00 | 8,0 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,10 | 7,0 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,25 | 5,9 | %0,1 | %0,1 | 1 | 1,19 |
| C++ | Red ağacı | 0,50 | 4,9 | %1,2 | %0,4 | 13 | 1,60 |
| C++ | Red ağacı | 1,00 | 3,6 | %5,1 | %1,8 | 35 | 2,14 |
| scipy | Red ağacı | 0,00 | 49,4 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,10 | 47,3 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,25 | 44,9 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,50 | 42,4 | %0,2 | %0,1 | 0 | 1,30 |
| scipy | Red ağacı | 1,00 | 39,6 | %2,6 | %1,3 | 24 | 1,72 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB*
