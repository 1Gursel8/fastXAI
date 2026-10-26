<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor seçimi (val, iki ağaç birlikte, tekil sorgu)**

| Motor | En iyi leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | p99 diğerlerinden kötü değil | Sonuç |
|---|---|---|---|---|---|---|
| C++ | 16 | 2,9 | 6,8 | 9,1 | evet | SEÇİLDİ |
| scipy (sözleşme sarmalayıcısı) | 32 | 35,4 | 42,7 | 47,4 | hayır |  |
| Saf Python | 8 | 138,4 | 410,8 | 578,9 | hayır |  |
| Yalın cKDTree (referans, seçime girmez) | 32 | 11,3 | 15,6 | 18,3 | — | seçime girmez |

*val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme motorlarından kötü değil; parite %100 (adım 18)*
