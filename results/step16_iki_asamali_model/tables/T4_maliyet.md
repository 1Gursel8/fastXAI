<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**İki aşamalı modelin maliyeti**

| Kalem | Değer |
|---|---|
| TreeSHAP, acil hat (tekil), p50 | 2,25 ms |
| TreeSHAP, doğrulama (toplu), başvuru başına | 1,49 ms |
| Toplu işleme kazancı | 1,51× |
| Ön açıklama yanıtı p50 / p99, doğrulama kaydıyla | 0,60 / 0,90 ms |
| Ön açıklama yanıtı p50 / p99, kayıtsız | 0,58 / 0,96 ms |
| Doğrulama worker'ı işleme hızı (1 süreç) | ~540 başvuru/sn |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3*
