<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama: hız ve kesin aramadan sapma (test)**

| Motor | Ağaç | ε | p50 (µs) | Centroid değişti | Sunulma değişti | Gösterilen ana neden değişti | En büyük mesafe oranı (≤ (1+ε)²) |
|---|---|---|---|---|---|---|---|
| C++ | Onay ağacı | 0,00 | 9,5 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,10 | 8,2 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,25 | 6,8 | %0,2 | %0,1 | 1 | 1,13 |
| C++ | Onay ağacı | 0,50 | 5,3 | %1,1 | %0,5 | 4 | 1,52 |
| C++ | Onay ağacı | 1,00 | 3,9 | %4,6 | %2,2 | 23 | 2,83 |
| scipy | Onay ağacı | 0,00 | 50,5 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,10 | 48,1 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,25 | 45,3 | %0,1 | %0,1 | 0 | 1,07 |
| scipy | Onay ağacı | 0,50 | 42,6 | %0,6 | %0,4 | 2 | 1,23 |
| scipy | Onay ağacı | 1,00 | 40,2 | %3,7 | %1,8 | 9 | 2,09 |
| C++ | Red ağacı | 0,00 | 7,5 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,10 | 6,5 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,25 | 5,5 | %0,1 | %0,1 | 1 | 1,19 |
| C++ | Red ağacı | 0,50 | 4,5 | %1,3 | %0,4 | 14 | 1,60 |
| C++ | Red ağacı | 1,00 | 3,3 | %5,4 | %1,9 | 37 | 2,14 |
| scipy | Red ağacı | 0,00 | 50,9 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,10 | 48,1 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,25 | 46,0 | %0,0 | %0,0 | 0 | 1,11 |
| scipy | Red ağacı | 0,50 | 43,6 | %0,3 | %0,1 | 0 | 1,30 |
| scipy | Red ağacı | 1,00 | 40,9 | %3,0 | %1,4 | 29 | 1,97 |

*d = 10 · centroid: onay 86.169, red 34.664 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
