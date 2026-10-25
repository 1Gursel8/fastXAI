<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranının CPU maliyeti (5000 test başvurusu, sunulan %57,1)**

| Doğrulama oranı | CPU / önbelleksiz (toplu) | CPU / önbelleksiz (tekil) | Düzeltilmeden kalan kritik tutarsızlık |
|---|---|---|---|
| 1,00 | 0,849 | 0,973 | 0 |
| 0,50 | 0,678 | 0,741 | 345 |
| 0,25 | 0,594 | 0,629 | 519 |
| 0,10 | 0,543 | 0,553 | 641 |
| 0,00 | 0,507 | 0,507 | 706 |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
