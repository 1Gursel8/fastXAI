<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Geri basınç ve eşik taraması, CPU sınırlı (3 tekrar ortalaması)**

| Koşul | Tepe hazır p50 ms | Tepe hazır p95 ms | Tepe hazır p99 ms | Acil kuyruk en çok | Boşalma sn | Doğrulama gecikmesi p50 sn | Doğrulama gecikmesi en çok | Tepe CPU |
|---|---|---|---|---|---|---|---|---|
| cpu2_dogrulama_kapali | 1,7 | 15,6 | 113,1 | 0 | 0,4 | — | — | 1,18 |
| cpu2_esik100 | 4,4 | 145,3 | 213,8 | 0 | 0,3 | 12,7 | 25,7 | 1,96 |
| cpu2_esik5 | 4,1 | 78,4 | 176,4 | 0 | 0,3 | 12,3 | 25,4 | 1,93 |
| cpu2_geri_basinc_acik | 4,2 | 145,2 | 316,5 | 0 | 0,4 | 12,3 | 25,5 | 1,92 |
| cpu2_geri_basinc_kapali | 4,1 | 122,5 | 206,4 | 0 | 0,4 | 12,4 | 25,5 | 1,94 |
| cpu4_dogrulama_kapali | 1,7 | 86,8 | 258,6 | 0 | 0,3 | — | — | 1,64 |
| cpu4_geri_basinc_acik | 1,9 | 95,4 | 264,3 | 0 | 0,3 | 18,1 | 35,0 | 2,60 |
| cpu4_geri_basinc_kapali | 1,8 | 83,6 | 236,2 | 0 | 0,3 | 18,1 | 35,0 | 2,57 |

*Docker Desktop (Linux arm64 VM, 8 CPU, 4 GB; Apple M1) · S3, 4 acil + 1 doğrulama worker'ı, CPU sınırlı (cpuset 2 / 4 çekirdek) · açık döngü profili: acil hatta tepede ≈1,10 × kapasite (adım 17 oranı) · 3 tekrar*
