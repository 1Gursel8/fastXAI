<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**S3: doğrulama hattı uzun koşumda**

| S3 iki aşamalı model | Değer |
|---|---|
| Doğrulanacak ön açıklama | 455.542 |
| Toplama süresinde (18 dk) doğrulanan pay | %100,00 |
| Doğrulama gecikmesi p50 / p95 / p99 / en çok (sn) | 17,0 / 187,4 / 192,3 / 194,4 |
| Kritik tutarsızlık (canlı, bütün / sınıra yakın) | %24,0 / %31,3 |
| Sunulan / hit / sınıra yakın pay | %81,7 / %99,7 / %10,1 |
| Kendi açıklaması p50 / p95 / p99 (sn) | 4,6 / 185,0 / 192,0 |
| Tepede TreeSHAP kayması (son döngü / ilk) | %0,4 |

*Doğrulama tavanı 200/sn (K21); son tarih 24 sa, koşum boyunca hiç devreye girmedi.*
