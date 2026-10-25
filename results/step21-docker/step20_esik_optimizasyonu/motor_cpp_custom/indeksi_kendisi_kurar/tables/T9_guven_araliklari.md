<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kapsam ve kritik tutarsızlık: %95 güven aralıkları (Clopper–Pearson)**

| Küme | Ağaç | Önce: kapsam [%95 GA] | Önce: kritik tutarsızlık | Sonra: kapsam | Sonra: kritik tutarsızlık |
|---|---|---|---|---|---|
| val | Onay ağacı | %36,1 [35,5; 36,8] | %25,0 [24,0; 26,1] | %50,3 [49,6; 51,0] | %25,0 [24,1; 25,9] |
| val | Red ağacı | %65,4 [64,4; 66,4] | %24,5 [23,4; 25,6] | %73,3 [72,4; 74,3] | %24,9 [23,8; 25,9] |
| val | Toplam | %45,8 [45,2; 46,4] | %24,8 [24,0; 25,5] | %57,9 [57,3; 58,5] | %24,9 [24,3; 25,6] |
| test | Onay ağacı | %36,0 [35,5; 36,4] | %25,4 [24,7; 26,1] | %50,5 [50,0; 51,0] | %25,7 [25,1; 26,3] ▲ |
| test | Red ağacı | %65,0 [64,3; 65,6] | %24,0 [23,3; 24,8] | %73,2 [72,6; 73,8] | %25,7 [25,0; 26,4] |
| test | Toplam | %45,5 [45,1; 45,9] | %24,7 [24,2; 25,2] | %57,9 [57,5; 58,3] | %25,7 [25,2; 26,1] ▲ |

*▲: aralığın tamamı hedefin (%25) üstünde · val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
