<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)**

| Yazma biçimi (broker Redis) | İstemci süresi p50 / p99 |
|---|---|
| kayıt (HSET+EXPIRE) | 0,097 / 0,116 ms |
| kayıt + bildirim, aynı pipeline | 0,084 / 0,225 ms |
| bildirim ayrı gidiş-dönüş | 0,090 / 0,110 ms |
| Redis sunucusunda XADD / HSET / EXPIRE | 1,82 / 0,51 / 0,44 µs |
| Olay başına bellek | ~103 bayt (100 bin sınır → ~10 MB) |

*Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider. · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
