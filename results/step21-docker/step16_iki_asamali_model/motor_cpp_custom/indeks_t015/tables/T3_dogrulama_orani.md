<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranı: yansız tahmin, bedel ve maliyet**

| Oran | Doğrulanan | Tahmin (%95 GA) | Gerçek | Düzeltilmeden kalan | 1.000 sunulan başına iş |
|---|---|---|---|---|---|
| 1,00 | 1.389 | %24,8 (%22,5–%27,0) | %24,8 | %0,0 | 1,41 sn |
| 0,50 | 660 | %25,0 (%21,7–%28,3) | %24,8 | %12,9 | 0,71 sn |
| 0,25 | 321 | %23,7 (%19,0–%28,3) | %24,8 | %19,3 | 0,35 sn |
| 0,10 | 118 | %22,9 (%15,3–%30,5) | %24,8 | %22,8 | 0,14 sn |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3 · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
