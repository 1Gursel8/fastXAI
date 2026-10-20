<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)**

| Yazma biçimi (broker Redis) | İstemci süresi p50 / p99 |
|---|---|
| kayıt (HSET+EXPIRE) | 0,109 / 0,180 ms |
| kayıt + bildirim, aynı pipeline | 0,127 / 0,161 ms |
| bildirim ayrı gidiş-dönüş | 0,110 / 0,177 ms |
| Redis sunucusunda XADD / HSET / EXPIRE | 1,26 / 0,32 / 0,24 µs |
| Olay başına bellek | ~103 bayt (100 bin sınır → ~10 MB) |

*Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider.*
