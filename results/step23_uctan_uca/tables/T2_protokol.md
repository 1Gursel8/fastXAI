<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**K30 denemeleri (geçersizler dahil, hiçbiri silinmedi)**

| Grup | Sistem | Deneme | Geçerli | HTTP hata | Zaman aşımı | Dış CPU % ort. | Geçersiz pencere en çok |
|---|---|---|---|---|---|---|---|
| dayaniklilik | S1 senkron saf TreeSHAP | 1 | 1 | 10.228 | 0 | 2,9 | %0,0 |
| dayaniklilik | S2 asenkron önbelleksiz | 1 | 1 | 33.465 | 0 | 3,5 | %2,1 |
| dayaniklilik | S3 Fast-XAI | 1 | 1 | 12.126 | 0 | 6,9 | %3,3 |
| duman_tepe | S3 Fast-XAI | 1 | 1 | 0 | 0 | 8,5 | %0,0 |
| istemci_tavani | — | 8 | 6 | 31.133 | 0 | 4,4 | %100,0 |
| tarama | S1 senkron saf TreeSHAP | 35 | 13 | 587.608 | 71.461 | 6,0 | %100,0 |
| tarama | S2 asenkron önbelleksiz | 35 | 13 | 657.717 | 111.705 | 6,8 | %100,0 |
| tarama | S3 Fast-XAI | 33 | 16 | 432.581 | 53.551 | 6,0 | %100,0 |
| tepe_vadi | S1 senkron saf TreeSHAP | 7 | 6 | 35.170 | 0 | 5,0 | %15,0 |
| tepe_vadi | S2 asenkron önbelleksiz | 6 | 6 | 31.930 | 0 | 3,7 | %10,0 |
| tepe_vadi | S3 Fast-XAI | 6 | 6 | 721 | 0 | 3,8 | %5,0 |

*Geçersiz pencere: 30 sn'de VM dışı CPU > %18 ya da istemci gecikmesi > 10 ms; pay > %10 ise deneme bir kez yeniden. Ayrıntı: data/step23_k30_runs.csv.*
