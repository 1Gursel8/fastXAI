<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor seçimi (val, iki ağaç birlikte, tekil sorgu)**

| Motor | En iyi leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | p99 diğerlerinden kötü değil | Sonuç |
|---|---|---|---|---|---|---|
| C++ | 16 | 6,2 | 19,8 | 29,7 | evet | SEÇİLDİ |
| scipy (sözleşme sarmalayıcısı) | 64 | 45,1 | 62,8 | 75,2 | hayır |  |
| Saf Python | 8 | 329,0 | 1.149,7 | 1.675,6 | hayır |  |
| Yalın cKDTree (referans, seçime girmez) | 32 | 15,2 | 25,5 | 32,2 | — | seçime girmez |

*val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme motorlarından kötü değil; parite %100 (adım 18) · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_t015*
