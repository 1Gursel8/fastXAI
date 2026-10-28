<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kırılma noktaları (dayanılan en yüksek adım)**

| Sistem | Dayanılan hız (ortanca) | Tekrar başına | İlk kırılan adım | En yüksek hazır/sn | Kapalı döngü C |
|---|---|---|---|---|---|
| S3 Fast-XAI | 940 | 940 / 940 / 940 | 1.140 / 1.140 / 1.140 | 1.140 | 1.569 |
| S2 asenkron önbelleksiz | 550 | 550 / 360 / 550 | 750 / 550 / 750 | 652 | 713 |
| S1 senkron saf TreeSHAP | 940 | 940 / 750 / 940 | 1.140 / 940 / 1.140 (geçersiz) | 940 | 1.199 |

*Dayanılan: işlenen ≥ %98 ve hazır p95 ≤ 100 ms, altındaki bütün adımlar da sağlıyor. — = en düşük adım da sağlamıyor / hiçbiri kırılmadı.*
