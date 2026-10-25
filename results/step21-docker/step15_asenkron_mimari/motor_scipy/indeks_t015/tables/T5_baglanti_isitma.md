<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bağlantı ısıtma: yeni servisin ilk istekleri**

|  | Isıtma kapalı (3 tekrar, ms) | Isıtma açık (3 tekrar, ms) |
|---|---|---|
| 1. istek | 16,8 · 12,6 · 13,9 | 2,5 · 2,7 · 2,5 |
| 2. istek | 1,3 · 1,1 · 1,2 | 1,2 · 1,2 · 1,1 |
| 3. istek | 0,9 · 0,9 · 1,0 | 0,9 · 0,8 · 0,9 |
| 4. istek | 0,9 · 0,9 · 0,9 | 0,8 · 0,8 · 0,9 |
| 5. istek | 0,8 · 0,8 · 0,9 | 0,8 · 0,8 · 0,9 |
| Servis kurulumu | 0,38 · 0,34 · 0,35 sn | 0,34 · 0,35 · 0,34 sn |

*Her tekrar yeni bir süreçte · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
