<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor seçimi (val, iki ağaç birlikte, tekil sorgu)**

| Motor | En iyi leaf_size | p50 (µs) | p95 (µs) | p99 (µs) | p99 diğerlerinden kötü değil | Sonuç |
|---|---|---|---|---|---|---|
| C++ | 16 | 8,7 | 25,0 | 36,0 | evet | SEÇİLDİ |
| scipy (sözleşme sarmalayıcısı) | 64 | 49,0 | 71,3 | 83,3 | hayır |  |
| Saf Python | 8 | 575,9 | 1.948,0 | 2.698,7 | hayır |  |
| Yalın cKDTree (referans, seçime girmez) | 32 | 17,8 | 31,8 | 41,2 | — | seçime girmez |

*val, iki ağaç birlikte: tekil sorgu p50 en düşük (eşitlikte p99 küçük olan); p99 diğer sözleşme motorlarından kötü değil; parite %100 (adım 18) · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
