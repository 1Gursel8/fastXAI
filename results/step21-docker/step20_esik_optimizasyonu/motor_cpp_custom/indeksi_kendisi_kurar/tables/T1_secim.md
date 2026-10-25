<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Golden-section ile seçilen eşikler (val) ve ızgara sağlaması**

| Ağaç | Arama aralığı | Seçilen T | İterasyon / kurulum | Kapı g | Kapsam (val) | Kritik tutars. (val) | Izgaranın en iyisi (T, kapsam) | Fark (golden − ızgara) | Python yedeği aynı sonuç |
|---|---|---|---|---|---|---|---|---|---|
| Onay ağacı | [0,05; 0,25] | 0,0793 | 12 / 15 | 0,74 | %50,3 | %25,0 | 0,09 (%49,4) | 0,86 puan | evet |
| Red ağacı | [0,05; 0,25] | 0,0923 | 12 / 15 | 0,85 | %73,3 | %24,9 | 0,09 (%72,2) | 1,18 puan | evet |

*val: onay 18.577, red 9.099 sorgu · d = 10 · kümeleme eşiği = 0,5·T · kapı hedefi: kritik tutarsızlık ≤ %25 · golden aralığı [0,05; 0,25], tolerans 0,001 · motor cpp_custom · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
