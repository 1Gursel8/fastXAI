<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bellek eğimi: sızıntı belirtisi var mı?**

| Sistem | Bileşen | Eğim MB/sa (1. döngüden sonra) | En çok MB |
|---|---|---|---|
| S3 Fast-XAI | toplam | -10,8 | 2711 |
| S3 Fast-XAI | API | 27,0 | 1331 |
| S3 Fast-XAI | acil worker'lar | -31,0 | 630 |
| S3 Fast-XAI | doğrulama worker'ı | -3,6 | 166 |
| S3 Fast-XAI | broker Redis | 8,0 | 593 |
| S3 Fast-XAI | cache Redis | 0,2 | 11 |
| S2 asenkron önbelleksiz | toplam | 9,8 | 2041 |
| S2 asenkron önbelleksiz | API | 47,8 | 824 |
| S2 asenkron önbelleksiz | acil worker'lar | -27,9 | 702 |
| S2 asenkron önbelleksiz | doğrulama worker'ı | -9,0 | 181 |
| S2 asenkron önbelleksiz | broker Redis | 0,2 | 323 |
| S2 asenkron önbelleksiz | cache Redis | 0,3 | 11 |
| S1 senkron saf TreeSHAP | toplam | 81,1 | 1234 |
| S1 senkron saf TreeSHAP | API | 80,8 | 1213 |
| S1 senkron saf TreeSHAP | broker Redis | 0,1 | 15 |
| S1 senkron saf TreeSHAP | cache Redis | 0,2 | 16 |
| S3 Fast-XAI | broker used_memory (en çok) | — | 465 |
| S3 Fast-XAI | VM'de kullanılabilir (en az) | — | 163 |
| S2 asenkron önbelleksiz | broker used_memory (en çok) | — | 270 |
| S2 asenkron önbelleksiz | VM'de kullanılabilir (en az) | — | 986 |
| S1 senkron saf TreeSHAP | broker used_memory (en çok) | — | 1 |
| S1 senkron saf TreeSHAP | VM'de kullanılabilir (en az) | — | 1712 |

*Eğim: 1. döngüden sonraki saniyelik belleğe doğrusal uyum. TTL (S2/S3) ve sınırlı depo (S1, D9) yüzünden kayıtlar ilk 20 dk'da birikip platoya ulaşmalı.*
