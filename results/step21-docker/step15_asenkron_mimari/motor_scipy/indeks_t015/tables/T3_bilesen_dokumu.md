<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)**

| Koşul | p50 | p99 | > 3 ms | XGBoost kararı p50 | Redis istemci p50 |
|---|---|---|---|---|---|
| Worker kapalı · arka arkaya | 0,73 | 0,84 | %0,0 | 0,160 | 0,212 |
| Worker kapalı · 5 ms aralık (meşgul bekleme) | 0,77 | 2,50 | %0,3 | 0,166 | 0,223 |
| Worker kapalı · 5 ms aralık (sleep) | 3,83 | 5,70 | %86,7 | 1,019 | 0,749 |
| 4 worker · 5 ms aralık (sleep) | 1,19 | 3,62 | %2,0 | 0,297 | 0,281 |
| 4 worker · arka arkaya (ilk denemenin koşulu) | 1,21 | 3,34 | %1,3 | 0,271 | 0,342 |

*Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
