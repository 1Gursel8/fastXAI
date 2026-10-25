<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Canlı doğrulama sonuçları — gruplara göre**

| Grup | Doğrulanan | Canlı kritik tutarsızlık | Adım 13 (aynı başvurular) | İlk-3 kümesi değişti | Ortalama kosinüs |
|---|---|---|---|---|---|
| Tümü | 1.699 | %23,8 | %23,8 | %84,3 | 0,742 |
| Onay ağacı | 992 | %23,1 | %23,1 | %84,8 | 0,741 |
| Red ağacı | 707 | %24,8 | %24,8 | %83,6 | 0,744 |
| Sınıra yakın | 190 | %27,9 | %27,9 | %86,8 | 0,680 |
| Sınırdan uzak | 1.509 | %23,3 | %23,3 | %84,0 | 0,750 |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3 · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
