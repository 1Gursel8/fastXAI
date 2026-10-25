<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bağlantı ısıtma: yeni servisin ilk istekleri**

|  | Isıtma kapalı (3 tekrar, ms) | Isıtma açık (3 tekrar, ms) |
|---|---|---|
| 1. istek | 15,0 · 12,8 · 12,9 | 2,5 · 2,5 · 2,5 |
| 2. istek | 1,3 · 1,2 · 1,3 | 1,2 · 1,1 · 1,2 |
| 3. istek | 1,0 · 1,0 · 1,1 | 1,0 · 1,0 · 1,0 |
| 4. istek | 0,8 · 0,8 · 0,9 | 0,8 · 0,8 · 0,8 |
| 5. istek | 0,9 · 0,9 · 0,9 | 0,9 · 0,9 · 0,8 |
| Servis kurulumu | 0,70 · 0,63 · 0,63 sn | 0,65 · 0,64 · 0,66 sn |

*Her tekrar yeni bir süreçte · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
