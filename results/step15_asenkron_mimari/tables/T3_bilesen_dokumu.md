<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)**

| Koşul | p50 | p99 | > 3 ms | XGBoost
kararı p50 | Redis
istemci p50 |
|---|---|---|---|---|---|
| Worker kapalı · arka arkaya | 0,98 | 1,59 | %0,0 | 0,166 | 0,446 |
| Worker kapalı · 5 ms aralık (meşgul bekleme) | 1,03 | 1,85 | %0,0 | 0,176 | 0,463 |
| Worker kapalı · 5 ms aralık (sleep) | 3,25 | 4,78 | %71,7 | 0,641 | 1,259 |
| 4 worker · 5 ms aralık (sleep) | 1,26 | 4,70 | %1,7 | 0,237 | 0,493 |
| 4 worker · arka arkaya (ilk denemenin koşulu) | 2,25 | 7,40 | %24,3 | 0,370 | 0,876 |

*Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz*
