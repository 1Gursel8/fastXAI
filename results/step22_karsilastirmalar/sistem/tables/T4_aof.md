<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Redis AOF hipotezi: koşum sırası × AOF**

| Koşul | Sıra | Tepe hazır p95 | Tepe hazır p99 | Tepe TreeSHAP ort. ms | AOF yeniden yazma görüldü | Fork sayısı | Acil kuyruk en çok |
|---|---|---|---|---|---|---|---|
| aof_acik | 1 | 32,4 | 85,5 | 2,336 | 1 | 4 | 0 |
| aof_acik | 2 | 146,4 | 328,5 | 2,321 | 1 | 5 | 0 |
| aof_acik | 3 | 69,2 | 218,3 | 2,317 | 1 | 5 | 0 |
| aof_kapali | 1 | 30,7 | 72,6 | 2,323 | 0 | 0 | 0 |
| aof_kapali | 2 | 106,3 | 309,0 | 2,344 | 0 | 0 | 0 |
| aof_kapali | 3 | 157,3 | 336,4 | 2,352 | 0 | 0 | 0 |

*Docker Desktop (Linux arm64 VM, 8 CPU, 4 GB; Apple M1) · S3, 6 çekirdek, tepe profili (S2 kapasitesi üstü) · her koşulda taze yığın, ISINMASIZ 3 ardışık koşum ("ilk doğrulamalı koşum" etkisi) · broker AOF açık ↔ kapalı*
