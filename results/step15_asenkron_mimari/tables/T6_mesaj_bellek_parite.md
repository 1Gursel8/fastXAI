<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Mesaj, bellek, dedup ve doğruluk**

| Ölçüm | Değer |
|---|---|
| Kuyruk mesajı (msgpack / JSON) | 1.140 / 2.125 bayt |
| Broker'da kayıt başına bellek | ~2,1 KB → 512 MB'ta ~250 bin istek |
| Worker başına RSS | 79 MB · 80 MB · 80 MB · 80 MB |
| Dedup: tekrar gönderilen sunulamayan başvuru | 53 / 53 kuyruğa gitmeden final |
| Worker SHAP'ı = süreç içi TreeSHAP (bit düzeyinde) | 1.057 / 1.057 |
| Karar ve sunulma durumu = adım 13 | %100 / %100 |

*4 worker'lı koşum*
