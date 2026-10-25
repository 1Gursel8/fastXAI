<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Ortam farkı: yerel (macOS) ↔ Docker (Linux), aynı motor ve indeks**

| Adım · ölçüm | Gösterge | Kol | Yerel | Docker | Docker / yerel |
|---|---|---|---|---|---|
| 14 · api_latency | servis: ön açıklama p50 (ms) | scipy · T = 0,15 | 0,335 | 0,320 | 0,96× |
| 14 · api_latency | servis: TreeSHAP yolu p50 (ms) | scipy · T = 0,15 | 2,303 | 2,248 | 0,98× |
| 14 · api_latency | HTTP: ön açıklama p50 (ms) | scipy · T = 0,15 | 1,271 | 1,863 | 1,47× |
| 14 · api_latency | HTTP: TreeSHAP yolu p50 (ms) | scipy · T = 0,15 | 3,275 | 3,841 | 1,17× |
| 14 · api_latency | hızlanma, servis (×) | scipy · T = 0,15 | 6,870 | 7,020 | 1,02× |
| 14 · api_latency | hızlanma, HTTP (×) | scipy · T = 0,15 | 2,580 | 2,060 | 0,80× |
| 14 · api_examples | karışık iş yükü: Fast-XAI ort. (ms) | scipy · T = 0,15 | 1,401 | 1,378 | 0,98× |
| 14 · api_examples | karışık iş yükü: önbelleksiz ort. (ms) | scipy · T = 0,15 | 2,291 | 2,254 | 0,98× |
| 14 · api_examples | karışık iş yükü: hızlanma (×) | scipy · T = 0,15 | 1,640 | 1,640 | 1,00× |
| 14 · api_examples | sunulan pay | scipy · T = 0,15 | 0,471 | 0,471 | 1,00× |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 1,0 toplu | scipy · T = 0,15 | 0,877 | 0,882 | 1,01× |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 0,0 | scipy · T = 0,15 | 0,599 | 0,602 | 1,00× |
| 14 · verification_cost | önbelleksiz CPU (sn) | scipy · T = 0,15 | 11,6 | 11,4 | 0,98× |
| 14 · verification_cost | sunulan pay | scipy · T = 0,15 | 0,461 | 0,461 | 1,00× |
| 15 · async_check_4w | yüksüz: ön açıklama p50 (ms) | scipy · T = 0,15 | 0,793 | 0,645 | 0,81× |
| 15 · async_check_4w | yüksüz: bekleyen p50 (ms) | scipy · T = 0,15 | 1,530 | 0,969 | 0,63× |
| 15 · async_check_4w | patlama: gönderim hızı (istek/sn) | scipy · T = 0,15 | 798,1 | 1.130 | 1,42× |
| 15 · async_check_4w | patlama: en derin kuyruk | scipy · T = 0,15 | 0,000 | 0,000 | — |
| 15 · async_check_4w | patlama: tamamlanma p50 (ms) | scipy · T = 0,15 | 3,936 | 3,382 | 0,86× |
| 15 · async_check_4w | patlama: tamamlanma p99 (ms) | scipy · T = 0,15 | 5,063 | 3,989 | 0,79× |
| 15 · async_check_4w | worker SHAP bit düzeyinde aynı (pay) | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 15 · async_check_1w | yüksüz: ön açıklama p50 (ms) | scipy · T = 0,15 | 0,744 | 0,613 | 0,82× |
| 15 · async_check_1w | yüksüz: bekleyen p50 (ms) | scipy · T = 0,15 | 1,426 | 0,935 | 0,66× |
| 15 · async_check_1w | patlama: gönderim hızı (istek/sn) | scipy · T = 0,15 | 938,6 | 1.280 | 1,36× |
| 15 · async_check_1w | patlama: en derin kuyruk | scipy · T = 0,15 | 488,0 | 557,0 | 1,14× |
| 15 · async_check_1w | patlama: tamamlanma p50 (ms) | scipy · T = 0,15 | 913,4 | 891,5 | 0,98× |
| 15 · async_check_1w | patlama: tamamlanma p99 (ms) | scipy · T = 0,15 | 1.634 | 1.743 | 1,07× |
| 15 · async_check_1w | worker SHAP bit düzeyinde aynı (pay) | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 15 · latency_breakdown | worker kapalı · arka arkaya: p50 (ms) | scipy · T = 0,15 | 0,979 | 0,732 | 0,75× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı: p50 (ms) | scipy · T = 0,15 | 3,247 | 3,829 | 1,18× |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı, meşgul bekleme: p50 (ms) | scipy · T = 0,15 | 1,029 | 0,765 | 0,74× |
| 15 · latency_breakdown | worker kapalı · ön açıklama yolu (karşılaştırma): p50 (ms) | scipy · T = 0,15 | 0,521 | 0,476 | 0,91× |
| 15 · latency_breakdown | 4 worker açık · arka arkaya: p50 (ms) | scipy · T = 0,15 | 2,251 | 1,206 | 0,54× |
| 15 · latency_breakdown | 4 worker açık · 5 ms aralıklı: p50 (ms) | scipy · T = 0,15 | 1,264 | 1,192 | 0,94× |
| 15 · latency_breakdown | 4 worker açık · ön açıklama yolu (karşılaştırma): p50 (ms) | scipy · T = 0,15 | 0,544 | 0,488 | 0,90× |
| 15 · warm_up | ısıtma kapalı: ilk istek medyanı (ms) | scipy · T = 0,15 | 17,4 | 13,9 | 0,80× |
| 15 · warm_up | ısıtma açık: ilk istek medyanı (ms) | scipy · T = 0,15 | 3,620 | 2,466 | 0,68× |
| 15 · worker_pool_check | prefork, 4 alt süreç: iş hızı (görev/sn) | scipy · T = 0,15 | 0,000 | 227,8 | — |
| 15 · worker_pool_check | threads, 4 iş parçacığı, prefetch 1: iş hızı (görev/sn) | scipy · T = 0,15 | 2,500 | 2,500 | 1,00× |
| 15 · worker_pool_check | threads, 4 iş parçacığı, prefetch 4: iş hızı (görev/sn) | scipy · T = 0,15 | 155,3 | 157,9 | 1,02× |
| 15 · worker_pool_check | solo, 1 süreç: iş hızı (görev/sn) | scipy · T = 0,15 | 297,5 | 328,6 | 1,10× |
| 15 · worker_pool_check | solo, 4 ayrı süreç (seçilen): iş hızı (görev/sn) | scipy · T = 0,15 | 861,7 | 996,3 | 1,16× |
| 15 · worker_pool_check | prefork, 4 alt süreç: hatalı görev | scipy · T = 0,15 | 50,0 | 0,000 | 0,00× |
| 15 · worker_pool_check | threads, 4 iş parçacığı, prefetch 1: hatalı görev | scipy · T = 0,15 | 0,000 | 0,000 | — |
| 15 · worker_pool_check | threads, 4 iş parçacığı, prefetch 4: hatalı görev | scipy · T = 0,15 | 0,000 | 0,000 | — |
| 15 · worker_pool_check | solo, 1 süreç: hatalı görev | scipy · T = 0,15 | 0,000 | 0,000 | — |
| 15 · worker_pool_check | solo, 4 ayrı süreç (seçilen): hatalı görev | scipy · T = 0,15 | 0,000 | 0,000 | — |
| 16 · verification_check | canlı kritik tutarsızlık | scipy · T = 0,15 | 0,248 | 0,248 | 1,00× |
| 16 · verification_check | çevrimdışıyla satır uyumu | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 16 · verification_check | toplu TreeSHAP, başvuru başına p50 (ms) | scipy · T = 0,15 | 1,486 | 1,443 | 0,97× |
| 16 · verification_check | acil hat tekil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,247 | 2,273 | 1,01× |
| 16 · verification_check | ön açıklama yanıtı, doğrulama kaydıyla p50 (ms) | scipy · T = 0,15 | 0,601 | 0,473 | 0,79× |
| 17 · dispatch_check | dogrulama_kapali: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,321 | 1,073 | 0,81× |
| 17 · dispatch_check | dogrulama_kapali: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 2.027 | 63,6 | 0,03× |
| 17 · dispatch_check | dogrulama_kapali: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,093 | 2,047 | 0,98× |
| 17 · dispatch_check | dogrulama_kapali: en derin acil kuyruk | scipy · T = 0,15 | 695,0 | 34,0 | 0,05× |
| 17 · dispatch_check | dogrulama_kapali: ortalama toplam CPU (%) | scipy · T = 0,15 | 12,2 | 10,3 | 0,84× |
| 17 · dispatch_check | geri_basinc_acik: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,212 | 1,155 | 0,95× |
| 17 · dispatch_check | geri_basinc_acik: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 1.881 | 250,6 | 0,13× |
| 17 · dispatch_check | geri_basinc_acik: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,085 | 2,103 | 1,01× |
| 17 · dispatch_check | geri_basinc_acik: en derin acil kuyruk | scipy · T = 0,15 | 644,0 | 96,0 | 0,15× |
| 17 · dispatch_check | geri_basinc_acik: ortalama toplam CPU (%) | scipy · T = 0,15 | 13,3 | 12,7 | 0,95× |
| 17 · dispatch_check | geri_basinc_acik: doğrulama gecikmesi p95 (sn) | scipy · T = 0,15 | 17,7 | 6,097 | 0,34× |
| 17 · dispatch_check | geri_basinc_acik: son tarih içinde doğrulanan pay | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 17 · dispatch_check | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,288 | 1,181 | 0,92× |
| 17 · dispatch_check | geri_basinc_kapali: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 2.314 | 288,9 | 0,12× |
| 17 · dispatch_check | geri_basinc_kapali: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,139 | 2,106 | 0,98× |
| 17 · dispatch_check | geri_basinc_kapali: en derin acil kuyruk | scipy · T = 0,15 | 760,0 | 116,0 | 0,15× |
| 17 · dispatch_check | geri_basinc_kapali: ortalama toplam CPU (%) | scipy · T = 0,15 | 14,8 | 12,7 | 0,86× |
| 17 · dispatch_check | geri_basinc_kapali: doğrulama gecikmesi p95 (sn) | scipy · T = 0,15 | 1,389 | 1,382 | 0,99× |
| 17 · dispatch_check | geri_basinc_kapali: son tarih içinde doğrulanan pay | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,321 | 1,041 | 0,79× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 2.027 | 1.024 | 0,50× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,093 | 2,037 | 0,97× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: en derin acil kuyruk | scipy · T = 0,15 | 695,0 | 383,0 | 0,55× |
| 17 · dispatch_check_ayarli | dogrulama_kapali: ortalama toplam CPU (%) | scipy · T = 0,15 | 12,2 | 10,7 | 0,88× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,212 | 1,051 | 0,87× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 1.881 | 1.070 | 0,57× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,085 | 2,037 | 0,98× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: en derin acil kuyruk | scipy · T = 0,15 | 644,0 | 397,0 | 0,62× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: ortalama toplam CPU (%) | scipy · T = 0,15 | 13,3 | 12,7 | 0,95× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: doğrulama gecikmesi p95 (sn) | scipy · T = 0,15 | 17,7 | 16,2 | 0,91× |
| 17 · dispatch_check_ayarli | geri_basinc_acik: son tarih içinde doğrulanan pay | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | scipy · T = 0,15 | 1,288 | 1,113 | 0,86× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: acil açıklama p95, tepe (ms) | scipy · T = 0,15 | 2.314 | 1.341 | 0,58× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: acil TreeSHAP p50 (ms) | scipy · T = 0,15 | 2,139 | 2,098 | 0,98× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: en derin acil kuyruk | scipy · T = 0,15 | 760,0 | 491,0 | 0,65× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: ortalama toplam CPU (%) | scipy · T = 0,15 | 14,8 | 13,0 | 0,88× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: doğrulama gecikmesi p95 (sn) | scipy · T = 0,15 | 1,389 | 1,424 | 1,03× |
| 17 · dispatch_check_ayarli | geri_basinc_kapali: son tarih içinde doğrulanan pay | scipy · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | accept · cpp_custom · single: p50 (µs) | bütün motorlar · T = 0,15 | 8,875 | 8,834 | 1,00× |
| 18 · cpp_check | accept · scipy · single: p50 (µs) | bütün motorlar · T = 0,15 | 52,4 | 48,9 | 0,93× |
| 18 · cpp_check | accept · python_pure · single: p50 (µs) | bütün motorlar · T = 0,15 | 653,1 | 591,8 | 0,91× |
| 18 · cpp_check | accept · cpp_custom · batch: p50 (µs) | bütün motorlar · T = 0,15 | 8,392 | 8,209 | 0,98× |
| 18 · cpp_check | accept · scipy · batch: p50 (µs) | bütün motorlar · T = 0,15 | 36,8 | 32,9 | 0,89× |
| 18 · cpp_check | reject · cpp_custom · single: p50 (µs) | bütün motorlar · T = 0,15 | 5,666 | 5,625 | 0,99× |
| 18 · cpp_check | reject · scipy · single: p50 (µs) | bütün motorlar · T = 0,15 | 44,6 | 43,9 | 0,98× |
| 18 · cpp_check | reject · python_pure · single: p50 (µs) | bütün motorlar · T = 0,15 | 438,6 | 364,2 | 0,83× |
| 18 · cpp_check | reject · cpp_custom · batch: p50 (µs) | bütün motorlar · T = 0,15 | 6,185 | 6,040 | 0,98× |
| 18 · cpp_check | reject · scipy · batch: p50 (µs) | bütün motorlar · T = 0,15 | 31,0 | 28,5 | 0,92× |
| 18 · cpp_check | parite val/accept · cpp_custom (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite val/accept · scipy (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite val/accept · python_pure (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite val/reject · cpp_custom (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite val/reject · scipy (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite val/reject · python_pure (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/accept · cpp_custom (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/accept · scipy (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/accept · python_pure (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/reject · cpp_custom (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/reject · scipy (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | parite test/reject · python_pure (pay) | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 18 · cpp_check | FMA deneyi off · accept: farklı mesafe | bütün motorlar · T = 0,15 | 0,000 | 0,000 | — |
| 18 · cpp_check | FMA deneyi default · accept: farklı mesafe | bütün motorlar · T = 0,15 | 33,0 | 33,0 | 1,00× |
| 18 · cpp_check | FMA deneyi fast · accept: farklı mesafe | bütün motorlar · T = 0,15 | 33,0 | 33,0 | 1,00× |
| 18 · cpp_check | FMA deneyi off · reject: farklı mesafe | bütün motorlar · T = 0,15 | 0,000 | 0,000 | — |
| 18 · cpp_check | FMA deneyi default · reject: farklı mesafe | bütün motorlar · T = 0,15 | 15,0 | 15,0 | 1,00× |
| 18 · cpp_check | FMA deneyi fast · reject: farklı mesafe | bütün motorlar · T = 0,15 | 15,0 | 15,0 | 1,00× |
| 19 · engine_compare | seçilen leaf_size | bütün motorlar · T = 0,15 | 32,0 | 16,0 | 0,50× |
| 19 · engine_compare | seçilen motor | bütün motorlar · T = 0,15 | 1,000 | 1,000 | 1,00× |
| 19 · engine_compare | cpp_custom: en iyi leaf_size | bütün motorlar · T = 0,15 | 32,0 | 16,0 | 0,50× |
| 19 · engine_compare | cpp_custom: tekil p50 (µs) | bütün motorlar · T = 0,15 | 6,375 | 6,209 | 0,97× |
| 19 · engine_compare | cpp_custom: tekil p99 (µs) | bütün motorlar · T = 0,15 | 31,5 | 29,7 | 0,94× |
| 19 · engine_compare | scipy: en iyi leaf_size | bütün motorlar · T = 0,15 | 64,0 | 64,0 | 1,00× |
| 19 · engine_compare | scipy: tekil p50 (µs) | bütün motorlar · T = 0,15 | 45,9 | 45,1 | 0,98× |
| 19 · engine_compare | scipy: tekil p99 (µs) | bütün motorlar · T = 0,15 | 82,7 | 75,2 | 0,91× |
| 19 · engine_compare | python_pure: en iyi leaf_size | bütün motorlar · T = 0,15 | 8,000 | 8,000 | 1,00× |
| 19 · engine_compare | python_pure: tekil p50 (µs) | bütün motorlar · T = 0,15 | 390,4 | 329,0 | 0,84× |
| 19 · engine_compare | python_pure: tekil p99 (µs) | bütün motorlar · T = 0,15 | 1.867 | 1.676 | 0,90× |
| 19 · engine_compare | seçilen leaf_size | bütün motorlar · adım 20 | 32,0 | 16,0 | 0,50× |
| 19 · engine_compare | seçilen motor | bütün motorlar · adım 20 | 1,000 | 1,000 | 1,00× |
| 19 · engine_compare | cpp_custom: en iyi leaf_size | bütün motorlar · adım 20 | 32,0 | 16,0 | 0,50× |
| 19 · engine_compare | cpp_custom: tekil p50 (µs) | bütün motorlar · adım 20 | 9,125 | 8,666 | 0,95× |
| 19 · engine_compare | cpp_custom: tekil p99 (µs) | bütün motorlar · adım 20 | 38,5 | 36,0 | 0,93× |
| 19 · engine_compare | scipy: en iyi leaf_size | bütün motorlar · adım 20 | 64,0 | 64,0 | 1,00× |
| 19 · engine_compare | scipy: tekil p50 (µs) | bütün motorlar · adım 20 | 50,6 | 49,0 | 0,97× |
| 19 · engine_compare | scipy: tekil p99 (µs) | bütün motorlar · adım 20 | 98,2 | 83,3 | 0,85× |
| 19 · engine_compare | python_pure: en iyi leaf_size | bütün motorlar · adım 20 | 8,000 | 8,000 | 1,00× |
| 19 · engine_compare | python_pure: tekil p50 (µs) | bütün motorlar · adım 20 | 622,9 | 575,9 | 0,92× |
| 19 · engine_compare | python_pure: tekil p99 (µs) | bütün motorlar · adım 20 | 2.850 | 2.699 | 0,95× |
| 20 · threshold_search | accept: seçilen T | C++ · kendisi kurar | 0,079 | 0,079 | 1,00× |
| 20 · threshold_search | accept: kapı | C++ · kendisi kurar | 0,740 | 0,740 | 1,00× |
| 20 · threshold_search | accept: val kapsamı | C++ · kendisi kurar | 0,503 | 0,503 | 1,00× |
| 20 · threshold_search | reject: seçilen T | C++ · kendisi kurar | 0,092 | 0,092 | 1,00× |
| 20 · threshold_search | reject: kapı | C++ · kendisi kurar | 0,850 | 0,850 | 1,00× |
| 20 · threshold_search | reject: val kapsamı | C++ · kendisi kurar | 0,733 | 0,733 | 1,00× |
| 20 · threshold_search | test kapsamı (sonra) | C++ · kendisi kurar | 0,579 | 0,579 | 1,00× |
| 20 · threshold_search | golden-section süresi, onay (sn) | C++ · kendisi kurar | 557,6 | 484,1 | 0,87× |
| 20 · threshold_search | ızgara süresi, yeniden kurarak (sn) | C++ · kendisi kurar | 906,3 | 834,7 | 0,92× |
| 13 · offline_eval | hit | bütün motorlar · T = 0,15 | 0,997 | 0,997 | 1,00× |
| 13 · offline_eval | kapsam | bütün motorlar · T = 0,15 | 0,455 | 0,455 | 1,00× |
| 13 · offline_eval | top-1 (sunulanlar) | bütün motorlar · T = 0,15 | 0,753 | 0,753 | 1,00× |
| 13 · offline_eval | kritik tutarsızlık | bütün motorlar · T = 0,15 | 0,247 | 0,247 | 1,00× |

*Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
