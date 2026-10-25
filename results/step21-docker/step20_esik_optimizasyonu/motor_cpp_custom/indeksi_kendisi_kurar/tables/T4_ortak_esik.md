<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Ağaç başına eşik ↔ tek ortak eşik (kapılar her durumda ağaç başına)**

| Yapılandırma | Eşik | Toplam kapsam (val) |
|---|---|---|
| Ağaç başına eşik (golden-section) | onay 0,0793 · red 0,0923 | %57,9 |
| Tek ortak eşik (ızgaranın en iyisi) | 0,09 | %56,9 |
| Önceki ortak eşik | 0,15 | %45,8 |

*val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
