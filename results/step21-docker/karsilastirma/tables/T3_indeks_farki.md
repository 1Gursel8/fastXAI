<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**İndeks farkı Docker içinde: T = 0,15 ↔ adım 20 indeksi (aynı motor)**

| Adım · ölçüm | Gösterge | Motor | T = 0,15 | Adım 20 |
|---|---|---|---|---|
| 14 · api_examples | karışık iş yükü: Fast-XAI ort. (ms) | C++ | 1,265 | 1,078 |
| 14 · api_examples | karışık iş yükü: Fast-XAI ort. (ms) | scipy | 1,378 | 1,201 |
| 14 · api_examples | karışık iş yükü: hızlanma (×) | C++ | 1,700 | 1,980 |
| 14 · api_examples | karışık iş yükü: hızlanma (×) | scipy | 1,640 | 1,890 |
| 14 · api_examples | karışık iş yükü: önbelleksiz ort. (ms) | C++ | 2,151 | 2,131 |
| 14 · api_examples | karışık iş yükü: önbelleksiz ort. (ms) | scipy | 2,254 | 2,265 |
| 14 · api_examples | sunulan pay | C++ | 0,471 | 0,566 |
| 14 · api_examples | sunulan pay | scipy | 0,471 | 0,566 |
| 14 · api_latency | HTTP: TreeSHAP yolu p50 (ms) | C++ | 3,688 | 3,692 |
| 14 · api_latency | HTTP: TreeSHAP yolu p50 (ms) | scipy | 3,841 | 3,527 |
| 14 · api_latency | HTTP: ön açıklama p50 (ms) | C++ | 1,754 | 1,751 |
| 14 · api_latency | HTTP: ön açıklama p50 (ms) | scipy | 1,863 | 1,561 |
| 14 · api_latency | hızlanma, HTTP (×) | C++ | 2,100 | 2,110 |
| 14 · api_latency | hızlanma, HTTP (×) | scipy | 2,060 | 2,260 |
| 14 · api_latency | hızlanma, servis (×) | C++ | 8,620 | 8,600 |
| 14 · api_latency | hızlanma, servis (×) | scipy | 7,020 | 6,760 |
| 14 · api_latency | servis: TreeSHAP yolu p50 (ms) | C++ | 2,156 | 2,158 |
| 14 · api_latency | servis: TreeSHAP yolu p50 (ms) | scipy | 2,248 | 2,245 |
| 14 · api_latency | servis: ön açıklama p50 (ms) | C++ | 0,250 | 0,251 |
| 14 · api_latency | servis: ön açıklama p50 (ms) | scipy | 0,320 | 0,332 |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 0,0 | C++ | 0,587 | 0,482 |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 0,0 | scipy | 0,602 | 0,507 |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 1,0 toplu | C++ | 0,873 | 0,833 |
| 14 · verification_cost | CPU / önbelleksiz, doğrulama 1,0 toplu | scipy | 0,882 | 0,849 |
| 14 · verification_cost | sunulan pay | C++ | 0,461 | 0,571 |
| 14 · verification_cost | sunulan pay | scipy | 0,461 | 0,571 |
| 14 · verification_cost | önbelleksiz CPU (sn) | C++ | 11,1 | 11,3 |
| 14 · verification_cost | önbelleksiz CPU (sn) | scipy | 11,4 | 11,6 |
| 15 · async_check_1w | patlama: en derin kuyruk | C++ | 617,0 | 475,0 |
| 15 · async_check_1w | patlama: en derin kuyruk | scipy | 557,0 | 411,0 |
| 15 · async_check_1w | patlama: gönderim hızı (istek/sn) | C++ | 1.449 | 1.609 |
| 15 · async_check_1w | patlama: gönderim hızı (istek/sn) | scipy | 1.280 | 1.371 |
| 15 · async_check_1w | patlama: tamamlanma p50 (ms) | C++ | 1.017 | 747,9 |
| 15 · async_check_1w | patlama: tamamlanma p50 (ms) | scipy | 891,5 | 659,5 |
| 15 · async_check_1w | patlama: tamamlanma p99 (ms) | C++ | 1.848 | 1.397 |
| 15 · async_check_1w | patlama: tamamlanma p99 (ms) | scipy | 1.743 | 1.208 |
| 15 · async_check_1w | worker SHAP bit düzeyinde aynı (pay) | C++ | 1,000 | 1,000 |
| 15 · async_check_1w | worker SHAP bit düzeyinde aynı (pay) | scipy | 1,000 | 1,000 |
| 15 · async_check_1w | yüksüz: bekleyen p50 (ms) | C++ | 0,838 | 0,835 |
| 15 · async_check_1w | yüksüz: bekleyen p50 (ms) | scipy | 0,935 | 0,921 |
| 15 · async_check_1w | yüksüz: ön açıklama p50 (ms) | C++ | 0,528 | 0,478 |
| 15 · async_check_1w | yüksüz: ön açıklama p50 (ms) | scipy | 0,613 | 0,583 |
| 15 · async_check_4w | patlama: en derin kuyruk | C++ | 0,000 | 0,000 |
| 15 · async_check_4w | patlama: en derin kuyruk | scipy | 0,000 | 0,000 |
| 15 · async_check_4w | patlama: gönderim hızı (istek/sn) | C++ | 1.266 | 1.367 |
| 15 · async_check_4w | patlama: gönderim hızı (istek/sn) | scipy | 1.130 | 1.202 |
| 15 · async_check_4w | patlama: tamamlanma p50 (ms) | C++ | 3,384 | 3,358 |
| 15 · async_check_4w | patlama: tamamlanma p50 (ms) | scipy | 3,382 | 3,363 |
| 15 · async_check_4w | patlama: tamamlanma p99 (ms) | C++ | 4,125 | 4,080 |
| 15 · async_check_4w | patlama: tamamlanma p99 (ms) | scipy | 3,989 | 3,915 |
| 15 · async_check_4w | worker SHAP bit düzeyinde aynı (pay) | C++ | 1,000 | 1,000 |
| 15 · async_check_4w | worker SHAP bit düzeyinde aynı (pay) | scipy | 1,000 | 1,000 |
| 15 · async_check_4w | yüksüz: bekleyen p50 (ms) | C++ | 0,849 | 0,847 |
| 15 · async_check_4w | yüksüz: bekleyen p50 (ms) | scipy | 0,969 | 0,947 |
| 15 · async_check_4w | yüksüz: ön açıklama p50 (ms) | C++ | 0,537 | 0,478 |
| 15 · async_check_4w | yüksüz: ön açıklama p50 (ms) | scipy | 0,645 | 0,606 |
| 15 · latency_breakdown | 4 worker açık · 5 ms aralıklı: p50 (ms) | C++ | 1,066 | 1,090 |
| 15 · latency_breakdown | 4 worker açık · 5 ms aralıklı: p50 (ms) | scipy | 1,192 | 1,190 |
| 15 · latency_breakdown | 4 worker açık · arka arkaya: p50 (ms) | C++ | 1,122 | 1,172 |
| 15 · latency_breakdown | 4 worker açık · arka arkaya: p50 (ms) | scipy | 1,206 | 1,213 |
| 15 · latency_breakdown | 4 worker açık · ön açıklama yolu (karşılaştırma): p50 (ms) | C++ | 0,443 | 0,435 |
| 15 · latency_breakdown | 4 worker açık · ön açıklama yolu (karşılaştırma): p50 (ms) | scipy | 0,488 | 0,518 |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı, meşgul bekleme: p50 (ms) | C++ | 0,713 | 0,702 |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı, meşgul bekleme: p50 (ms) | scipy | 0,765 | 0,764 |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı: p50 (ms) | C++ | 3,910 | 3,298 |
| 15 · latency_breakdown | worker kapalı · 5 ms aralıklı: p50 (ms) | scipy | 3,829 | 3,495 |
| 15 · latency_breakdown | worker kapalı · arka arkaya: p50 (ms) | C++ | 0,673 | 0,668 |
| 15 · latency_breakdown | worker kapalı · arka arkaya: p50 (ms) | scipy | 0,732 | 0,756 |
| 15 · latency_breakdown | worker kapalı · ön açıklama yolu (karşılaştırma): p50 (ms) | C++ | 0,417 | 0,413 |
| 15 · latency_breakdown | worker kapalı · ön açıklama yolu (karşılaştırma): p50 (ms) | scipy | 0,476 | 0,482 |
| 15 · warm_up | ısıtma açık: ilk istek medyanı (ms) | C++ | 3,075 | 3,107 |
| 15 · warm_up | ısıtma açık: ilk istek medyanı (ms) | scipy | 2,466 | 2,520 |
| 15 · warm_up | ısıtma kapalı: ilk istek medyanı (ms) | C++ | 14,6 | 12,8 |
| 15 · warm_up | ısıtma kapalı: ilk istek medyanı (ms) | scipy | 13,9 | 12,9 |
| 16 · verification_check | acil hat tekil TreeSHAP p50 (ms) | C++ | 2,259 | 2,283 |
| 16 · verification_check | acil hat tekil TreeSHAP p50 (ms) | scipy | 2,273 | 2,258 |
| 16 · verification_check | canlı kritik tutarsızlık | C++ | 0,248 | 0,238 |
| 16 · verification_check | canlı kritik tutarsızlık | scipy | 0,248 | 0,238 |
| 16 · verification_check | toplu TreeSHAP, başvuru başına p50 (ms) | C++ | 1,414 | 1,415 |
| 16 · verification_check | toplu TreeSHAP, başvuru başına p50 (ms) | scipy | 1,443 | 1,422 |
| 16 · verification_check | çevrimdışıyla satır uyumu | C++ | 1,000 | 1,000 |
| 16 · verification_check | çevrimdışıyla satır uyumu | scipy | 1,000 | 1,000 |
| 16 · verification_check | ön açıklama yanıtı, doğrulama kaydıyla p50 (ms) | C++ | 0,390 | 0,398 |
| 16 · verification_check | ön açıklama yanıtı, doğrulama kaydıyla p50 (ms) | scipy | 0,473 | 0,480 |
| 17 · dispatch_check | dogrulama_kapali: acil TreeSHAP p50 (ms) | C++ | 2,041 | 2,041 |
| 17 · dispatch_check | dogrulama_kapali: acil TreeSHAP p50 (ms) | scipy | 2,047 | 2,057 |
| 17 · dispatch_check | dogrulama_kapali: acil açıklama p95, tepe (ms) | C++ | 170,7 | 10,5 |
| 17 · dispatch_check | dogrulama_kapali: acil açıklama p95, tepe (ms) | scipy | 63,6 | 11,1 |
| 17 · dispatch_check | dogrulama_kapali: en derin acil kuyruk | C++ | 74,0 | 4,000 |
| 17 · dispatch_check | dogrulama_kapali: en derin acil kuyruk | scipy | 34,0 | 6,000 |
| 17 · dispatch_check | dogrulama_kapali: ilk yanıt p95, tepe (ms) | C++ | 0,964 | 0,921 |
| 17 · dispatch_check | dogrulama_kapali: ilk yanıt p95, tepe (ms) | scipy | 1,073 | 1,055 |
| 17 · dispatch_check | dogrulama_kapali: ortalama toplam CPU (%) | C++ | 10,3 | 9,500 |
| 17 · dispatch_check | dogrulama_kapali: ortalama toplam CPU (%) | scipy | 10,3 | 9,700 |
| 17 · dispatch_check | geri_basinc_acik: acil TreeSHAP p50 (ms) | C++ | 2,080 | 2,108 |
| 17 · dispatch_check | geri_basinc_acik: acil TreeSHAP p50 (ms) | scipy | 2,103 | 2,131 |
| 17 · dispatch_check | geri_basinc_acik: acil açıklama p95, tepe (ms) | C++ | 77,1 | 12,3 |
| 17 · dispatch_check | geri_basinc_acik: acil açıklama p95, tepe (ms) | scipy | 250,6 | 15,5 |
| 17 · dispatch_check | geri_basinc_acik: doğrulama gecikmesi p95 (sn) | C++ | 1,786 | 1,498 |
| 17 · dispatch_check | geri_basinc_acik: doğrulama gecikmesi p95 (sn) | scipy | 6,097 | 1,505 |
| 17 · dispatch_check | geri_basinc_acik: en derin acil kuyruk | C++ | 31,0 | 4,000 |
| 17 · dispatch_check | geri_basinc_acik: en derin acil kuyruk | scipy | 96,0 | 11,0 |
| 17 · dispatch_check | geri_basinc_acik: ilk yanıt p95, tepe (ms) | C++ | 0,985 | 0,990 |
| 17 · dispatch_check | geri_basinc_acik: ilk yanıt p95, tepe (ms) | scipy | 1,155 | 1,171 |
| 17 · dispatch_check | geri_basinc_acik: ortalama toplam CPU (%) | C++ | 12,4 | 12,2 |
| 17 · dispatch_check | geri_basinc_acik: ortalama toplam CPU (%) | scipy | 12,7 | 12,5 |
| 17 · dispatch_check | geri_basinc_acik: son tarih içinde doğrulanan pay | C++ | 1,000 | 1,000 |
| 17 · dispatch_check | geri_basinc_acik: son tarih içinde doğrulanan pay | scipy | 1,000 | 1,000 |
| 17 · dispatch_check | geri_basinc_kapali: acil TreeSHAP p50 (ms) | C++ | 2,082 | 2,100 |
| 17 · dispatch_check | geri_basinc_kapali: acil TreeSHAP p50 (ms) | scipy | 2,106 | 2,122 |
| 17 · dispatch_check | geri_basinc_kapali: acil açıklama p95, tepe (ms) | C++ | 72,6 | 12,5 |
| 17 · dispatch_check | geri_basinc_kapali: acil açıklama p95, tepe (ms) | scipy | 288,9 | 14,3 |
| 17 · dispatch_check | geri_basinc_kapali: doğrulama gecikmesi p95 (sn) | C++ | 1,382 | 1,497 |
| 17 · dispatch_check | geri_basinc_kapali: doğrulama gecikmesi p95 (sn) | scipy | 1,382 | 1,503 |
| 17 · dispatch_check | geri_basinc_kapali: en derin acil kuyruk | C++ | 32,0 | 8,000 |
| 17 · dispatch_check | geri_basinc_kapali: en derin acil kuyruk | scipy | 116,0 | 15,0 |
| 17 · dispatch_check | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | C++ | 0,994 | 0,991 |
| 17 · dispatch_check | geri_basinc_kapali: ilk yanıt p95, tepe (ms) | scipy | 1,181 | 1,150 |
| 17 · dispatch_check | geri_basinc_kapali: ortalama toplam CPU (%) | C++ | 12,5 | 12,3 |
| 17 · dispatch_check | geri_basinc_kapali: ortalama toplam CPU (%) | scipy | 12,7 | 12,5 |
| 17 · dispatch_check | geri_basinc_kapali: son tarih içinde doğrulanan pay | C++ | 1,000 | 1,000 |
| 17 · dispatch_check | geri_basinc_kapali: son tarih içinde doğrulanan pay | scipy | 1,000 | 1,000 |

*Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
