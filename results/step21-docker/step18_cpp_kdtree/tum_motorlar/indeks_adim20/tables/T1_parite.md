<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Parite: oracle (kaba kuvvet) ile karşılaştırma, bit düzeyinde**

| Küme | Ağaç | Sorgu | Hit | C++: aynı indeks / aynı mesafe / n | scipy | Saf Python |
|---|---|---|---|---|---|---|
| val | Onay ağacı | 18.577 | %89,3 | 18.577 / 18.577 / 18.577 | 18.577 / 18.577 / 18.577 | 18.577 / 18.577 / 18.577 |
| val | Red ağacı | 9.099 | %93,3 | 9.099 / 9.099 / 9.099 | 9.099 / 9.099 / 9.099 | 9.099 / 9.099 / 9.099 |
| test | Onay ağacı | 41.313 | %88,9 | 41.313 / 41.313 / 41.313 | 41.313 / 41.313 / 41.313 | 41.313 / 41.313 / 41.313 |
| test | Red ağacı | 20.190 | %93,0 | 20.190 / 20.190 / 20.190 | 20.190 / 20.190 / 20.190 | 20.190 / 20.190 / 20.190 |

*d = 10 · centroid: onay 86.169, red 34.664 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
