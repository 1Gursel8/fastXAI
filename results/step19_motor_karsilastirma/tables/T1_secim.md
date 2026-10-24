<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor seçimi (val, iki ağaç birlikte, tekil sorgu)**

| Motor | En iyi leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | p99 diğerlerinden kötü değil | Sonuç |
|---|---|---|---|---|---|---|
| C++ | 32 | 6,4 | 20,8 | 31,5 | evet | SEÇİLDİ |
| scipy (sözleşme sarmalayıcısı) | 64 | 45,9 | 67,5 | 82,7 | hayır |  |
| Saf Python | 8 | 390,4 | 1.315,7 | 1.867,4 | hayır |  |
| Yalın cKDTree (referans, seçime girmez) | 64 | 14,7 | 27,6 | 37,6 | — | seçime girmez |

*val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme motorlarından kötü değil; parite %100 (adım 18)*
