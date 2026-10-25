<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)**

| Koşul | p50 | p99 | > 3 ms | XGBoost kararı p50 | Redis istemci p50 |
|---|---|---|---|---|---|
| Worker kapalı · arka arkaya | 0,76 | 1,12 | %0,0 | 0,164 | 0,216 |
| Worker kapalı · 5 ms aralık (meşgul bekleme) | 0,76 | 1,82 | %0,3 | 0,167 | 0,223 |
| Worker kapalı · 5 ms aralık (sleep) | 3,50 | 5,43 | %63,0 | 0,815 | 0,748 |
| 4 worker · 5 ms aralık (sleep) | 1,19 | 2,27 | %0,3 | 0,296 | 0,288 |
| 4 worker · arka arkaya (ilk denemenin koşulu) | 1,21 | 2,42 | %0,7 | 0,272 | 0,345 |

*Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
