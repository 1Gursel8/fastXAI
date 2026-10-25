<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)**

| Yazma biçimi (broker Redis) | İstemci süresi p50 / p99 |
|---|---|
| kayıt (HSET+EXPIRE) | 0,099 / 0,143 ms |
| kayıt + bildirim, aynı pipeline | 0,112 / 0,171 ms |
| bildirim ayrı gidiş-dönüş | 0,090 / 0,112 ms |
| Redis sunucusunda XADD / HSET / EXPIRE | 1,73 / 0,51 / 0,39 µs |
| Olay başına bellek | ~103 bayt (100 bin sınır → ~10 MB) |

*Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider. · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
