<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Tepe-vadi: tepe dönemi ve sonrası (tekrarların ortancası; hata / zaman aşımı toplam)**

| Profil | Sistem | Tekrar | Tepe ilk yanıt p50 | Tepe ilk yanıt p99 | Tepe hazır p95 ms | Tepe hazır p99 ms | Tepe kendi p95 sn | Hata | Zaman aşımı | Acil kuyruk boşalma sn | Doğrulama boşalma sn | Tepe CPU çekirdek |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 kapasitesinin altında tepe | S3 Fast-XAI | 3 | 1,69 | 30 | 8 | 29 | 127,8 | 0 | 0 | 0 | 150 | 2,34 |
| S1 kapasitesinin altında tepe | S2 asenkron önbelleksiz | 3 | 6,85 | 353 | 8.107 | 8.169 | 8,1 | 0 | 0 | 0 | 0 | 5,09 |
| S1 kapasitesinin altında tepe | S1 senkron saf TreeSHAP | 3 | 3,38 | 40 | 9 | 40 | 0,0 | 0 | 0 | 0 | 0 | 2,75 |
| S1 kapasitesinin üstünde tepe | S3 Fast-XAI | 3 | 209,36 | 14.086 | 10.614 | 14.062 | 241,1 | 721 | 0 | 0 | 292 | 4,76 |
| S1 kapasitesinin üstünde tepe | S2 asenkron önbelleksiz | 3 | 6853,89 | 36.603 | 51.172 | 66.619 | 51,2 | 31.930 | 1.878 | 40 | 0 | 5,37 |
| S1 kapasitesinin üstünde tepe | S1 senkron saf TreeSHAP | 3 | 6359,18 | 37.100 | 27.493 | 37.100 | 27,5 | 29.017 | 1.397 | 0 | 0 | 4,96 |

*Boşalma: tepenin bitişinden kuyruğun tepe öncesi düzeyine (+5) dönmesine kadar. Tepe CPU: 30 sn kayan ortalamanın en büyüğü.*
