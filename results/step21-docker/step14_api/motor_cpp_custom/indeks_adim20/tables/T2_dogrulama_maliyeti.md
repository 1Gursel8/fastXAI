<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranının CPU maliyeti (5000 test başvurusu, sunulan %57,1)**

| Doğrulama oranı | CPU / önbelleksiz (toplu) | CPU / önbelleksiz (tekil) | Düzeltilmeden kalan kritik tutarsızlık |
|---|---|---|---|
| 1,00 | 0,833 | 0,962 | 0 |
| 0,50 | 0,658 | 0,725 | 345 |
| 0,25 | 0,571 | 0,604 | 519 |
| 0,10 | 0,516 | 0,530 | 641 |
| 0,00 | 0,482 | 0,482 | 706 |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
