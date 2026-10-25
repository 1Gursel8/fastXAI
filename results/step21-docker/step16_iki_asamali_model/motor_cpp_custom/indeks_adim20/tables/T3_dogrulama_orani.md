<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranı: yansız tahmin, bedel ve maliyet**

| Oran | Doğrulanan | Tahmin (%95 GA) | Gerçek | Düzeltilmeden kalan | 1.000 sunulan başına iş |
|---|---|---|---|---|---|
| 1,00 | 1.699 | %23,8 (%21,8–%25,8) | %23,8 | %0,0 | 1,42 sn |
| 0,50 | 824 | %25,2 (%22,3–%28,2) | %23,8 | %11,5 | 0,71 sn |
| 0,25 | 390 | %25,4 (%21,1–%29,7) | %23,8 | %17,9 | 0,35 sn |
| 0,10 | 161 | %21,1 (%14,8–%27,4) | %23,8 | %21,8 | 0,14 sn |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3 · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
