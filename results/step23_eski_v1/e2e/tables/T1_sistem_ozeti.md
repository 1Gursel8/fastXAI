<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Uzun koşum: üç sistem (2'şer saat, aynı profil)**

| Sistem | İstek | HTTP hata | Yeniden deneme | Sunulan | İlk yanıt p50 ms | İlk yanıt p99 ms | Hazır p50 ms | Hazır p99 ms | Tepede hazır p99 ms | Tepe CPU çekirdek | CPU ms / istek | Bellek en çok MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3 Fast-XAI (API 4 süreç) | 557.640 | %0,000 | 973 | %81,7 | 2,05 | 16,0 | 2,70 | 16,7 | 22,4 | 2,27 | 5,48 | 2711 |
| S2 asenkron önbelleksiz (API 4 süreç) | 557.640 | %0,000 | 3.041 | %0,0 | 3,38 | 192,0 | 8,38 | 12082,1 | 12234,3 | 5,12 | 7,96 | 2041 |
| S1 senkron saf TreeSHAP (API 5 süreç) | 557.640 | %0,000 | 421 | %0,0 | 3,98 | 19,0 | 3,98 | 19,0 | 29,1 | 2,78 | 5,40 | 1234 |

*Tepe CPU: 30 sn kayan ortalamanın en büyüğü. CPU ms / istek: bütün koşumun çekirdek-saniyesi / istek.*
