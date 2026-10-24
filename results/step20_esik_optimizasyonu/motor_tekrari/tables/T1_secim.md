<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor seçimi (val, iki ağaç birlikte, tekil sorgu)**

| Motor | En iyi leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | p99 diğerlerinden kötü değil | Sonuç |
|---|---|---|---|---|---|---|
| C++ | 32 | 9,1 | 26,9 | 38,5 | evet | SEÇİLDİ |
| scipy (sözleşme sarmalayıcısı) | 64 | 50,6 | 79,5 | 98,2 | hayır |  |
| Saf Python | 8 | 622,9 | 2.064,2 | 2.850,5 | hayır |  |
| Yalın cKDTree (referans, seçime girmez) | 32 | 18,2 | 35,4 | 46,2 | — | seçime girmez |

*val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme motorlarından kötü değil; parite %100 (adım 18)*
