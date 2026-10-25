<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)**

| Yazma biçimi (broker Redis) | İstemci süresi p50 / p99 |
|---|---|
| kayıt (HSET+EXPIRE) | 0,098 / 0,118 ms |
| kayıt + bildirim, aynı pipeline | 0,111 / 0,137 ms |
| bildirim ayrı gidiş-dönüş | 0,090 / 0,103 ms |
| Redis sunucusunda XADD / HSET / EXPIRE | 1,79 / 0,50 / 0,40 µs |
| Olay başına bellek | ~103 bayt (100 bin sınır → ~10 MB) |

*Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider. · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
