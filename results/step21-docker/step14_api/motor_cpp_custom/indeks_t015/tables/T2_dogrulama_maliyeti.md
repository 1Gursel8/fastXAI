<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranının CPU maliyeti (5000 test başvurusu, sunulan %46,1)**

| Doğrulama oranı | CPU / önbelleksiz (toplu) | CPU / önbelleksiz (tekil) | Düzeltilmeden kalan kritik tutarsızlık |
|---|---|---|---|
| 1,00 | 0,873 | 0,976 | 0 |
| 0,50 | 0,730 | 0,785 | 264 |
| 0,25 | 0,660 | 0,686 | 413 |
| 0,10 | 0,615 | 0,624 | 504 |
| 0,00 | 0,587 | 0,587 | 560 |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
