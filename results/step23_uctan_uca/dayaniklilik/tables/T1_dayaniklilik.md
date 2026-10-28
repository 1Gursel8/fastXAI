<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Dayanıklılık özeti (S1 üstü tepe, 4 döngü)**

| Sistem | İstek | Hata | Zaman aşımı | İlk yanıt p50 ms | Tepe ilk yanıt p99 | Tepe hazır p99 ms | Doğrulama p95 sn | CPU ms /istek | Bellek en çok MB | API bellek MB/sa | Tepe p99 eğimi/döngü | Geçerli |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3 Fast-XAI | 502.400 | 12.126 | 0 | 5,05 | 25.853 | 25.553 | 160,4 | 6,62 | 2.754 | -58,0 | 5251,85 | evet |
| S2 asenkron önbelleksiz | 502.400 | 33.465 | 551 | 3,29 | 38.501 | 57.161 | — | 7,97 | 2.291 | 10,4 | 1076,66 | evet |
| S1 senkron saf TreeSHAP | 502.400 | 10.228 | 0 | 8,76 | 35.859 | 35.859 | — | 6,54 | 1.574 | 53,6 | 4293,16 | evet |

*Bellek eğimi: 1. döngüden sonra doğrusal uydurma. Tepe p99 eğimi: döngü başına ms.*
