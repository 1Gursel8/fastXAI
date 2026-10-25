<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama: hız ve kesin aramadan sapma (test)**

| Motor | Ağaç | ε | p50 (µs) | Centroid değişti | Sunulma değişti | Gösterilen ana neden değişti | En büyük mesafe oranı (≤ (1+ε)²) |
|---|---|---|---|---|---|---|---|
| C++ | Onay ağacı | 0,00 | 7,1 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,10 | 6,2 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Onay ağacı | 0,25 | 4,9 | %0,0 | %0,0 | 0 | 1,06 |
| C++ | Onay ağacı | 0,50 | 3,8 | %0,8 | %0,4 | 1 | 1,43 |
| C++ | Onay ağacı | 1,00 | 2,8 | %5,1 | %2,3 | 7 | 2,54 |
| scipy | Onay ağacı | 0,00 | 50,6 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,10 | 47,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,25 | 44,6 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Onay ağacı | 0,50 | 42,8 | %0,0 | %0,0 | 1 | 1,05 |
| scipy | Onay ağacı | 1,00 | 40,1 | %1,6 | %0,8 | 1 | 1,52 |
| C++ | Red ağacı | 0,00 | 5,4 | %0,0 | %0,0 | 0 | 1,00 |
| C++ | Red ağacı | 0,10 | 4,8 | %0,0 | %0,0 | 0 | 1,02 |
| C++ | Red ağacı | 0,25 | 4,1 | %0,1 | %0,0 | 0 | 1,20 |
| C++ | Red ağacı | 0,50 | 3,3 | %0,9 | %0,6 | 3 | 1,75 |
| C++ | Red ağacı | 1,00 | 2,4 | %4,9 | %2,2 | 23 | 2,45 |
| scipy | Red ağacı | 0,00 | 44,5 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,10 | 44,0 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,25 | 42,2 | %0,0 | %0,0 | 0 | 1,00 |
| scipy | Red ağacı | 0,50 | 40,6 | %0,1 | %0,0 | 0 | 1,10 |
| scipy | Red ağacı | 1,00 | 38,8 | %1,3 | %0,7 | 7 | 2,00 |

*d = 10 · centroid: onay 37.308, red 16.787 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · tekil sorgu 3.000/ağaç, 2 tur · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
