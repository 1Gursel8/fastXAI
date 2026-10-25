<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)**

| Yazma biçimi (broker Redis) | İstemci süresi p50 / p99 |
|---|---|
| kayıt (HSET+EXPIRE) | 0,098 / 0,124 ms |
| kayıt + bildirim, aynı pipeline | 0,112 / 0,154 ms |
| bildirim ayrı gidiş-dönüş | 0,090 / 0,103 ms |
| Redis sunucusunda XADD / HSET / EXPIRE | 1,82 / 0,53 / 0,41 µs |
| Olay başına bellek | ~103 bayt (100 bin sınır → ~10 MB) |

*Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider. · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
