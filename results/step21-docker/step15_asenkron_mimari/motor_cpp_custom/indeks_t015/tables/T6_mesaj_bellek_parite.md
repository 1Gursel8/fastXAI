<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Mesaj, bellek, dedup ve doğruluk**

| Ölçüm | Değer |
|---|---|
| Kuyruk mesajı (msgpack / JSON) | 1.140 / 2.126 bayt |
| Broker'da kayıt başına bellek | ~3,3 KB → 512 MB'ta ~250 bin istek |
| Worker başına RSS | 235 MB · 235 MB · 234 MB · 234 MB |
| Dedup: tekrar gönderilen sunulamayan başvuru | 53 / 53 kuyruğa gitmeden final |
| Worker SHAP'ı = süreç içi TreeSHAP (bit düzeyinde) | 1.057 / 1.057 |
| Karar ve sunulma durumu = adım 13 | %100 / %100 |

*4 worker'lı koşum · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
