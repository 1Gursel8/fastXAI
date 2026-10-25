<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)**

| Koşul | p50 | p99 | > 3 ms | XGBoost kararı p50 | Redis istemci p50 |
|---|---|---|---|---|---|
| Worker kapalı · arka arkaya | 0,67 | 0,80 | %0,0 | 0,159 | 0,212 |
| Worker kapalı · 5 ms aralık (meşgul bekleme) | 0,71 | 2,27 | %0,3 | 0,171 | 0,225 |
| Worker kapalı · 5 ms aralık (sleep) | 3,91 | 4,87 | %76,7 | 1,244 | 0,886 |
| 4 worker · 5 ms aralık (sleep) | 1,07 | 2,23 | %0,3 | 0,287 | 0,283 |
| 4 worker · arka arkaya (ilk denemenin koşulu) | 1,12 | 2,98 | %1,0 | 0,268 | 0,363 |

*Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
