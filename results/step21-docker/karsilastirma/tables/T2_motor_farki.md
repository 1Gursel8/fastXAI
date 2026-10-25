<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Motor farkı Docker içinde: scipy ↔ C++ (aynı indeks, süre göstergeleri)**

| Adım · ölçüm | Gösterge | İndeks | scipy | C++ | C++ / scipy |
|---|---|---|---|---|---|
| 14 · api_examples | karışık iş yükü: Fast-XAI ort. (ms) | adım 20 | 1,201 | 1,078 | 0,90× |
| 14 · api_examples | karışık iş yükü: Fast-XAI ort. (ms) | T = 0,15 | 1,378 | 1,265 | 0,92× |
| 14 · api_examples | karışık iş yükü: önbelleksiz ort. (ms) | adım 20 | 2,265 | 2,131 | 0,94× |
| 14 · api_examples | karışık iş yükü: önbelleksiz ort. (ms) | T = 0,15 | 2,254 | 2,151 | 0,95× |
| 14 · api_latency | HTTP: TreeSHAP yolu p50 (ms) | adım 20 | 3,527 | 3,692 | 1,05× |
| 14 · api_latency | HTTP: TreeSHAP yolu p50 (ms) | T = 0,15 | 3,841 | 3,688 | 0,96× |
| 14 · api_latency | HTTP: ön açıklama p50 (ms) | adım 20 | 1,561 | 1,751 | 1,12× |
| 14 · api_latency | HTTP: ön açıklama p50 (ms) | T = 0,15 | 1,863 | 1,754 | 0,94× |
| 14 · api_latency | servis: TreeSHAP yolu p50 (ms) | adım 20 | 2,245 | 2,158 | 0,96× |
| 14 · api_latency | servis: TreeSHAP yolu p50 (ms) | T = 0,15 | 2,248 | 2,156 | 0,96× |
| 14 · api_latency | servis: ön açıklama p50 (ms) | adım 20 | 0,332 | 0,251 | 0,76× |
| 14 · api_latency | servis: ön açıklama p50 (ms) | T = 0,15 | 0,320 | 0,250 | 0,78× |
| 15 · async_check_1w | patlama: tamamlanma p50 (ms) | adım 20 | 659,5 | 747,9 | 1,13× |
| 15 · async_check_1w | patlama: tamamlanma p50 (ms) | T = 0,15 | 891,5 | 1.017 | 1,14× |
| 15 · async_check_1w | patlama: tamamlanma p99 (ms) | adım 20 | 1.208 | 1.397 | 1,16× |
| 15 · async_check_1w | patlama: tamamlanma p99 (ms) | T = 0,15 | 1.743 | 1.848 | 1,06× |
| 15 · async_check_1w | yüksüz: bekleyen p50 (ms) | adım 20 | 0,921 | 0,835 | 0,91× |
| 15 · async_check_1w | yüksüz: bekleyen p50 (ms) | T = 0,15 | 0,935 | 0,838 | 0,90× |
| 15 · async_check_1w | yüksüz: ön açıklama p50 (ms) | adım 20 | 0,583 | 0,478 | 0,82× |
| 15 · async_check_1w | yüksüz: ön açıklama p50 (ms) | T = 0,15 | 0,613 | 0,528 | 0,86× |
| 15 · async_check_4w | patlama: tamamlanma p50 (ms) | adım 20 | 3,363 | 3,358 | 1,00× |
| 15 · async_check_4w | patlama: tamamlanma p50 (ms) | T = 0,15 | 3,382 | 3,384 | 1,00× |
| 15 · async_check_4w | patlama: tamamlanma p99 (ms) | adım 20 | 3,915 | 4,080 | 1,04× |
| 15 · async_check_4w | patlama: tamamlanma p99 (ms) | T = 0,15 | 3,989 | 4,125 | 1,03× |
| 15 · async_check_4w | yüksüz: bekleyen p50 (ms) | adım 20 | 0,947 | 0,847 | 0,89× |
| 15 · async_check_4w | yüksüz: bekleyen p50 (ms) | T = 0,15 | 0,969 | 0,849 | 0,88× |
| 15 · async_check_4w | yüksüz: ön açıklama p50 (ms) | adım 20 | 0,606 | 0,478 | 0,79× |
| 15 · async_check_4w | yüksüz: ön açıklama p50 (ms) | T = 0,15 | 0,645 | 0,537 | 0,83× |
| 15 · latency_breakdown | 4 worker açık · 5 ms aralıklı: p50 (ms) | adım 20 | 1,190 | 1,090 | 0,92× |
| 15 · latency_breakdown | 4 worker açık · 5 ms aralıklı: p50 (ms) | T = 0,15 | 1,192 | 1,066 | 0,89× |
| 15 · latency_breakdown | 4 worker açık · arka arkaya: p50 (ms) | adım 20 | 1,213 | 1,172 | 0,97× |
| 15 · latency_breakdown | 4 worker açık · arka arkaya: p50 (ms) | T = 0,15 | 1,206 | 1,122 | 0,93× |
| 15 · latency_breakdown | 4 worker açık · ön açıklama yolu (karşılaştırma): p50 (ms) | adım 20 | 0,518 | 0,435 | 0,84× |
| 15 · latency_breakdown | 4 worker açık · ön açıklama yolu (karşılaştırma): p50 (ms) | T = 0,15 | 0,488 | 0,443 | 0,91× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı, meşgul bekleme: p50 (ms) | adım 20 | 0,764 | 0,702 | 0,92× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı, meşgul bekleme: p50 (ms) | T = 0,15 | 0,765 | 0,713 | 0,93× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı: p50 (ms) | adım 20 | 3,495 | 3,298 | 0,94× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı: p50 (ms) | T = 0,15 | 3,829 | 3,910 | 1,02× |
| 15 · latency_breakdown | worker kapalı · arka arkaya: p50 (ms) | adım 20 | 0,756 | 0,668 | 0,88× |
| 15 · latency_breakdown | worker kapalı · arka arkaya: p50 (ms) | T = 0,15 | 0,732 | 0,673 | 0,92× |
| 15 · latency_breakdown | worker kapalı · ön açıklama yolu (karşılaştırma): p50 (ms) | adım 20 | 0,482 | 0,413 | 0,86× |
| 15 · latency_breakdown | worker kapalı · ön açıklama yolu (karşılaştırma): p50 (ms) | T = 0,15 | 0,476 | 0,417 | 0,88× |
| 15 · warm_up | ısıtma açık: ilk istek medyanı (ms) | adım 20 | 2,520 | 3,107 | 1,23× |
| 15 · warm_up | ısıtma açık: ilk istek medyanı (ms) | T = 0,15 | 2,466 | 3,075 | 1,25× |
| 15 · warm_up | ısıtma kapalı: ilk istek medyanı (ms) | adım 20 | 12,9 | 12,8 | 0,99× |
| 15 · warm_up | ısıtma kapalı: ilk istek medyanı (ms) | T = 0,15 | 13,9 | 14,6 | 1,05× |
| 16 · verification_check | acil hat tekil TreeSHAP p50 (ms) | adım 20 | 2,258 | 2,283 | 1,01× |
| 16 · verification_check | acil hat tekil TreeSHAP p50 (ms) | T = 0,15 | 2,273 | 2,259 | 0,99× |
| 16 · verification_check | toplu TreeSHAP, başvuru başına p50 (ms) | adım 20 | 1,422 | 1,415 | 1,00× |
| 16 · verification_check | toplu TreeSHAP, başvuru başına p50 (ms) | T = 0,15 | 1,443 | 1,414 | 0,98× |
| 16 · verification_check | ön açıklama yanıtı, doğrulama kaydıyla p50 (ms) | adım 20 | 0,480 | 0,398 | 0,83× |
| 16 · verification_check | ön açıklama yanıtı, doğrulama kaydıyla p50 (ms) | T = 0,15 | 0,473 | 0,390 | 0,82× |
| 17 · dispatch_check | dogrulama_kapali: acil TreeSHAP p50 (ms) | adım 20 | 2,057 | 2,041 | 0,99× |
| 17 · dispatch_check | dogrulama_kapali: acil TreeSHAP p50 (ms) | T = 0,15 | 2,047 | 2,041 | 1,00× |
| 17 · dispatch_check | dogrulama_kapali: acil açıklama p95, tepe (ms) | adım 20 | 11,1 | 10,5 | 0,94× |
| 17 · dispatch_check | dogrulama_kapali: acil açıklama p95, tepe (ms) | T = 0,15 | 63,6 | 170,7 | 2,68× |
| 17 · dispatch_check | dogrulama_kapali: ilk yanıt p95, tepe (ms) | adım 20 | 1,055 | 0,921 | 0,87× |
| 17 · dispatch_check | dogrulama_kapali: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,073 | 0,964 | 0,90× |
| 17 · dispatch_check | geri_basinc_acik: acil TreeSHAP p50 (ms) | adım 20 | 2,131 | 2,108 | 0,99× |
| 17 · dispatch_check | geri_basinc_acik: acil TreeSHAP p50 (ms) | T = 0,15 | 2,103 | 2,080 | 0,99× |
| 17 · dispatch_check | geri_basinc_acik: acil açıklama p95, tepe (ms) | adım 20 | 15,5 | 12,3 | 0,79× |
| 17 · dispatch_check | geri_basinc_acik: acil açıklama p95, tepe (ms) | T = 0,15 | 250,6 | 77,1 | 0,31× |
| 17 · dispatch_check | geri_basinc_acik: ilk yanıt p95, tepe (ms) | adım 20 | 1,171 | 0,990 | 0,85× |
| 17 · dispatch_check | geri_basinc_acik: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,155 | 0,985 | 0,85× |
| 17 · dispatch_check | geri_basinc_kapali: acil TreeSHAP p50 (ms) | adım 20 | 2,122 | 2,100 | 0,99× |
| 17 · dispatch_check | geri_basinc_kapali: acil TreeSHAP p50 (ms) | T = 0,15 | 2,106 | 2,082 | 0,99× |
| 17 · dispatch_check | geri_basinc_kapali: acil açıklama p95, tepe (ms) | adım 20 | 14,3 | 12,5 | 0,88× |
| 17 · dispatch_check | geri_basinc_kapali: acil açıklama p95, tepe (ms) | T = 0,15 | 288,9 | 72,6 | 0,25× |
| 17 · dispatch_check | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | adım 20 | 1,150 | 0,991 | 0,86× |
| 17 · dispatch_check | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,181 | 0,994 | 0,84× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: acil TreeSHAP p50 (ms) | T = 0,15 | 2,037 | 2,030 | 1,00× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: acil açıklama p95, tepe (ms) | T = 0,15 | 1.024 | 915,7 | 0,89× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,041 | 0,919 | 0,88× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: acil TreeSHAP p50 (ms) | T = 0,15 | 2,037 | 2,036 | 1,00× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: acil açıklama p95, tepe (ms) | T = 0,15 | 1.070 | 1.159 | 1,08× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,051 | 0,982 | 0,93× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: acil TreeSHAP p50 (ms) | T = 0,15 | 2,098 | 2,084 | 0,99× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: acil açıklama p95, tepe (ms) | T = 0,15 | 1.341 | 1.174 | 0,88× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | T = 0,15 | 1,113 | 0,974 | 0,88× |

*Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
