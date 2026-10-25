<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Spec kaybı (w1·RMSE − w2·hit) ↔ hedefli kapsam kaybı (ızgarada)**

| Ağaç | Spec kaybının seçtiği T | hit | RMSE (hit'lerde) | o T'de kapsam (hedefli kapı) | Hedefli kaybın seçtiği T | Kapsam |
|---|---|---|---|---|---|---|
| Onay ağacı | 0,10 | %96,8 | 0,0389 | %45,8 | 0,0793 | %50,3 |
| Red ağacı | 0,10 | %95,3 | 0,0360 | %71,6 | 0,0923 | %73,3 |

*Spec kaybı seçimde kullanılmadı (kullanıcı kararı); bileşenler ızgarada 0–1'e ölçeklendi · val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
