<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bağlantı ısıtma: yeni servisin ilk istekleri**

|  | Isıtma kapalı (3 tekrar, ms) | Isıtma açık (3 tekrar, ms) |
|---|---|---|
| 1. istek | 15,8 · 12,8 · 12,8 | 3,1 · 3,1 · 3,3 |
| 2. istek | 1,1 · 1,0 · 1,1 | 0,9 · 0,9 · 1,0 |
| 3. istek | 0,8 · 0,8 · 0,9 | 0,8 · 0,9 · 0,9 |
| 4. istek | 0,8 · 0,8 · 0,7 | 0,8 · 0,8 · 0,8 |
| 5. istek | 0,7 · 0,8 · 0,7 | 0,7 · 0,8 · 0,8 |
| Servis kurulumu | 0,77 · 0,70 · 0,70 sn | 0,73 · 0,71 · 0,75 sn |

*Her tekrar yeni bir süreçte · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
