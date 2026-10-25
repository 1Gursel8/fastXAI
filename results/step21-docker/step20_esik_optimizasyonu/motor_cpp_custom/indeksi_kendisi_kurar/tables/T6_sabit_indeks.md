<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yeniden kurma ↔ sabit indeks: kazancın kaynağı ve tek-modluluk**

| Ağaç | Yeniden kurarak: ızgaranın en iyisi | İndeks sabit: ızgaranın en iyisi | İndeks sabit: golden-section | Izgarada yerel tepe (yeniden / sabit) |
|---|---|---|---|---|
| Onay ağacı | 0,09 · %49,4 | 0,20 · %36,2 | 0,0995 · %36,3 | 4 / 4 |
| Red ağacı | 0,09 · %72,2 | 0,13 · %66,3 | 0,1368 · %66,5 | 6 / 2 |

*val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
