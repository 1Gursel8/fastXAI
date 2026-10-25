<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Canlı doğrulama sonuçları — gruplara göre**

| Grup | Doğrulanan | Canlı kritik tutarsızlık | Adım 13 (aynı başvurular) | İlk-3 kümesi değişti | Ortalama kosinüs |
|---|---|---|---|---|---|
| Tümü | 1.389 | %24,8 | %24,8 | %87,4 | 0,718 |
| Onay ağacı | 748 | %25,8 | %25,8 | %87,0 | 0,707 |
| Red ağacı | 641 | %23,6 | %23,6 | %87,8 | 0,731 |
| Sınıra yakın | 150 | %30,7 | %30,7 | %90,7 | 0,658 |
| Sınırdan uzak | 1.239 | %24,1 | %24,1 | %87,0 | 0,725 |

*3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3 · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
