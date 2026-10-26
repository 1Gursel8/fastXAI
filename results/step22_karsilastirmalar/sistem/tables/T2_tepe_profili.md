<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Tepe profili: gecikme, kuyruk, CPU (spec §7 madde 9; 3 tekrar ortalaması)**

| Sistem | Profil | Tepe ilk yanıt p95 | Tepe hazır p50 | Tepe hazır p95 | Tepe hazır p99 | Kendi gerçek p50 ms | Acil kuyruk en çok | Boşalma sn | Tepe CPU çekirdek | Toplam CPU çek·sn | Tepe CPU azalması (S2'ye göre) | Toplam CPU oranı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 senkron saf TreeSHAP (5 süreç) | tepe_alti | 3,3 | 2,9 | 3,3 | 4,6 | 3 | 0 | 0,3 | 1,26 | 40 | %58,9 | 0,628 |
| S1 senkron saf TreeSHAP (5 süreç) | tepe_ustu | 4,0 | 3,2 | 4,0 | 7,4 | 3 | 0 | 0,4 | 2,42 | 57 | %28,6 | 0,564 |
| S2 asenkron önbelleksiz | tepe_alti | 262,6 | 4,2 | 155,4 | 276,9 | 4 | 0 | 0,2 | 3,07 | 63 | %0,0 | 1,000 |
| S2 asenkron önbelleksiz | tepe_ustu | 11802,4 | 2482,0 | 9505,7 | 9673,2 | 2482 | 4 | 0,2 | 3,39 | 100 | %0,0 | 1,000 |
| S2, API 4 süreç | tepe_alti | 2,7 | 4,3 | 5,2 | 9,3 | 4 | 0 | 0,2 | 2,24 | 64 | %27,0 | 1,014 |
| S2, API 4 süreç | tepe_ustu | 15,1 | 11,1 | 45,5 | 59,7 | 11 | 42 | 0,2 | 4,89 | 103 | %-44,2 | 1,024 |
| S3 Fast-XAI | tepe_alti | 2,2 | 1,2 | 4,7 | 7,1 | 6363 | 0 | 0,3 | 1,80 | 46 | %41,4 | 0,730 |
| S3 Fast-XAI | tepe_ustu | 134,3 | 1,7 | 123,5 | 269,5 | 14287 | 0 | 0,3 | 2,67 | 63 | %21,1 | 0,630 |
| S3, API 4 süreç | tepe_alti | 2,1 | 1,3 | 4,6 | 6,0 | 6424 | 0 | 0,3 | 1,89 | 47 | %38,6 | 0,748 |
| S3, API 4 süreç | tepe_ustu | 2,8 | 1,3 | 4,7 | 7,7 | 13598 | 0 | 0,3 | 2,65 | 65 | %21,8 | 0,644 |

*Docker Desktop (Linux arm64 VM, 8 CPU, 4 GB; Apple M1) · sistem konteynerleri cpuset 0–5 (6 çekirdek), istemci ayrı konteyner cpuset 6–7, 2 süreç · koşul başına 3 tekrar (çizgi ortalama, bant en az–en çok) · adım 17/21 protokolü · açık döngü tepe profilleri (kalibrasyon: step22_calibration.json)*
