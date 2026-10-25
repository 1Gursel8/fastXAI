<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**docker compose up ile bütün sistem: uçtan uca doğrulama**

| Gösterge | Değer |
|---|---|
| docker compose up (sağlıklı olana kadar) | 9,0 sn |
| Servisler | api, beat, redis-broker, redis-cache worker-dispatch, worker-urgent, worker-verify |
| HTTP hatası | 0 |
| Sunulan pay | %55,9 |
| Final olmadan kalan | 0 |
| Doğrulanmadan kalan | 0 |
| Karar aynı (çevrimdışı ile) | 2.300 / 2.300 |
| Sunulma aynı | 2.300 / 2.300 |
| Olasılık aynı (6 hane) | 2.292 / 2.300 |
| Patlama gönderim hızı | 517 istek/sn |
| İlk yanıt, HTTP (yüksüz, bekleyen) p50 / p99 | 2,59 / 5,87 ms |
| İlk yanıt, HTTP (yüksüz, ön açıklama) p50 / p99 | 1,87 / 3,44 ms |
| Açıklamanın hazır olması, sunucu ölçümü (yüksüz, bekleyen) p50 / p99 | 4,49 / 26,86 ms |
|   aynı, istemcide yoklamayla (yüksüz; yoklama turu sınırlı) | 28,3 / 47,7 ms |
| İlk yanıt, HTTP (patlama, bekleyen) p50 / p99 | 2,08 / 5,36 ms |
| İlk yanıt, HTTP (patlama, ön açıklama) p50 / p99 | 1,54 / 3,44 ms |
| Açıklamanın hazır olması, sunucu ölçümü (patlama, bekleyen) p50 / p99 | 3,46 / 5,46 ms |
|   aynı, istemcide yoklamayla (patlama; yoklama turu sınırlı) | 2324,3 / 3848,7 ms |
| Doğrulamanın gelmesi, sunucu ölçümü (Beat 5 sn turları dahil) p50 / p99 | 2,9 / 5,5 sn |

*Compose: 2 Redis + API + 4 acil + 1 doğrulama + sevkiyat + Beat, istemci ayrı konteynerde, HTTP (Compose ağı) · adım 20 indeksi, C++ · VM dışı host CPU ort. %12,3*
