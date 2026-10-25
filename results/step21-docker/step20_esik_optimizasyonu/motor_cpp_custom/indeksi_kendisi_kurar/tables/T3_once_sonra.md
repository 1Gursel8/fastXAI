<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Önce ↔ sonra: val (seçim) ve test (yalnızca rapor)**

| Küme | Ağaç | Eşik T | Kapı g | Kapsam | Kritik tutarsızlık | Hit | Centroid |
|---|---|---|---|---|---|---|---|
| val | Onay ağacı | 0,15 → 0,0793 | 0,63 → 0,74 | %36,1 → %50,3 | %25,0 → %25,0 | %99,8 → %89,3 | 37.308 → 86.169 |
| val | Red ağacı | 0,15 → 0,0923 | 0,75 → 0,85 | %65,4 → %73,3 | %24,5 → %24,9 | %99,5 → %93,3 | 16.787 → 34.664 |
| val | Toplam |  |  | %45,8 → %57,9 | %24,8 → %24,9 | %99,7 → %90,6 |  |
| test | Onay ağacı | 0,15 → 0,0793 | 0,63 → 0,74 | %36,0 → %50,5 | %25,4 → %25,7 | %99,8 → %88,9 | 37.308 → 86.169 |
| test | Red ağacı | 0,15 → 0,0923 | 0,75 → 0,85 | %65,0 → %73,2 | %24,0 → %25,7 | %99,4 → %93,0 | 16.787 → 34.664 |
| test | Toplam |  |  | %45,5 → %57,9 | %24,7 → %25,7 | %99,7 → %90,3 |  |

*Kapılar val'de seçildi; test kümesi hiçbir seçime girmedi · val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
