<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)**

| Koşul | p50 | p99 | > 3 ms | XGBoost kararı p50 | Redis istemci p50 |
|---|---|---|---|---|---|
| Worker kapalı · arka arkaya | 0,67 | 0,81 | %0,0 | 0,157 | 0,211 |
| Worker kapalı · 5 ms aralık (meşgul bekleme) | 0,70 | 2,72 | %1,0 | 0,165 | 0,222 |
| Worker kapalı · 5 ms aralık (sleep) | 3,30 | 4,92 | %72,7 | 0,976 | 0,714 |
| 4 worker · 5 ms aralık (sleep) | 1,09 | 2,77 | %0,7 | 0,298 | 0,287 |
| 4 worker · arka arkaya (ilk denemenin koşulu) | 1,17 | 3,03 | %1,3 | 0,271 | 0,393 |

*Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
