<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Parite: oracle (kaba kuvvet) ile karşılaştırma, bit düzeyinde**

| Küme | Ağaç | Sorgu | Hit | C++: aynı indeks /
aynı mesafe / n | scipy | Saf Python |
|---|---|---|---|---|---|---|
| val | Onay ağacı | 18.577 | %99,8 | 18.577 / 18.577 / 18.577 | 18.577 / 18.577 / 18.577 | 18.577 / 18.577 / 18.577 |
| val | Red ağacı | 9.099 | %99,5 | 9.099 / 9.099 / 9.099 | 9.099 / 9.099 / 9.099 | 9.099 / 9.099 / 9.099 |
| test | Onay ağacı | 41.313 | %99,8 | 41.313 / 41.313 / 41.313 | 41.313 / 41.313 / 41.313 | 41.313 / 41.313 / 41.313 |
| test | Red ağacı | 20.190 | %99,4 | 20.190 / 20.190 / 20.190 | 20.190 / 20.190 / 20.190 | 20.190 / 20.190 / 20.190 |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB*
