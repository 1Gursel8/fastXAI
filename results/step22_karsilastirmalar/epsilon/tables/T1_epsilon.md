<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**ε-yaklaşık arama (val, ideal indeks)**

| ε | Tekil p50 µs | Tekil p99 µs | Toplu onay µs/sorgu | Toplu red µs/sorgu | Centroid değişti | Hit değişti | Sunulma değişti | Kapsam | Kritik tutarsızlık |
|---|---|---|---|---|---|---|---|---|---|
| 0,00 | 2,96 | 9,5 | 2,72 | 2,65 | %0,00 | %0,00 | %0,00 | %82,4 | %24,1 |
| 0,10 | 2,71 | 8,3 | 2,34 | 2,31 | %0,01 | %0,00 | %0,00 | %82,4 | %24,1 |
| 0,25 | 2,46 | 7,1 | 1,98 | 1,97 | %0,14 | %0,00 | %0,03 | %82,4 | %24,1 |
| 0,50 | 2,17 | 5,8 | 1,64 | 1,64 | %1,07 | %0,00 | %0,27 | %82,4 | %24,1 |
| 1,00 | 1,88 | 4,5 | 1,30 | 1,29 | %4,57 | %0,04 | %1,16 | %82,4 | %24,1 |

*val · ideal yapılandırma (combo_d6+pool_both+scale0.25) · motor cpp_custom · sistem ε = 0 kalır (K24) · Apple M1, 8 GB*
