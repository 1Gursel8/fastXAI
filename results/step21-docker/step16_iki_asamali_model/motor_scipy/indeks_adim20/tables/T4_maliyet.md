<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**İki aşamalı modelin maliyeti**

| Kalem | Değer |
|---|---|
| TreeSHAP, acil hat (tekil), p50 | 2,26 ms |
| TreeSHAP, doğrulama (toplu), başvuru başına | 1,42 ms |
| Toplu işleme kazancı | 1,59× |
| Ön açıklama yanıtı p50 / p99, doğrulama kaydıyla | 0,48 / 0,64 ms |
| Ön açıklama yanıtı p50 / p99, kayıtsız | 0,46 / 0,64 ms |
| Doğrulama worker'ı işleme hızı (1 süreç) | ~572 başvuru/sn |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3 · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
