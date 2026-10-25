<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranının CPU maliyeti (5000 test başvurusu, sunulan %46,1)**

| Doğrulama oranı | CPU / önbelleksiz (toplu) | CPU / önbelleksiz (tekil) | Düzeltilmeden kalan kritik tutarsızlık |
|---|---|---|---|
| 1,00 | 0,882 | 0,983 | 0 |
| 0,50 | 0,744 | 0,800 | 264 |
| 0,25 | 0,673 | 0,700 | 413 |
| 0,10 | 0,629 | 0,639 | 504 |
| 0,00 | 0,602 | 0,602 | 560 |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
