<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bağlantı ısıtma: yeni servisin ilk istekleri**

|  | Isıtma kapalı (3 tekrar, ms) | Isıtma açık (3 tekrar, ms) |
|---|---|---|
| 1. istek | 14,6 · 14,1 · 23,9 | 2,9 · 3,7 · 3,1 |
| 2. istek | 1,1 · 1,2 · 1,5 | 0,9 · 1,1 · 1,2 |
| 3. istek | 0,8 · 0,8 · 1,1 | 0,8 · 0,8 · 0,9 |
| 4. istek | 0,8 · 0,9 · 0,9 | 0,7 · 0,8 · 0,8 |
| 5. istek | 0,8 · 0,9 · 0,8 | 0,8 · 0,7 · 0,7 |
| Servis kurulumu | 0,41 · 0,42 · 0,42 sn | 0,38 · 0,38 · 0,45 sn |

*Her tekrar yeni bir süreçte · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
