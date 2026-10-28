<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Bütün denemeler (geçersizler dahil, hiçbiri silinmedi)**

| Grup | Koşul | Deneme | Geçerli | İstek | HTTP hata | Yeniden deneme | Geçersiz pencere | Dış CPU % ort. |
|---|---|---|---|---|---|---|---|---|
| kalibrasyon | {'cond': 'kalibrasyon_S2api4', 'system': 'S2api4', 'overrides': {'redis.result_ttl_seconds': 1200}, 'broker_maxmemory': '512mb', 'load': {'kind': 'closed', 'users': 200, 'duration': 25}} | rep0_a0 | evet | 18.251 | 0 | — | — | 6,7 |
| kalibrasyon | {'cond': 'kalibrasyon_S3api4', 'system': 'S3api4', 'overrides': {'redis.result_ttl_seconds': 1200}, 'broker_maxmemory': '512mb', 'load': {'kind': 'closed', 'users': 200, 'duration': 25}} | rep0_a0 | evet | 38.471 | 0 | — | — | 7,7 |
| bellek_olcumu | S3api4_400rps | rep0_a0 | evet | 72.000 | 0 | 254 | %0,0 | 16,4 |
| e2e | S1 | rep0_a0 | evet | 557.640 | 0 | 421 | %0,0 | 2,5 |
| e2e | S2api4 | rep0_a0 | evet | 557.640 | 999 | 4.117 | %1,7 | 3,7 |
| e2e | S2api4 | rep1_a0 | evet | 557.640 | 0 | 3.041 | %0,0 | 3,6 |
| e2e | S3api4 | rep0_a0 | evet | 557.640 | 0 | 973 | %0,8 | 3,3 |
| oncelik | oncelik_acik | rep0_a0 | hayır | 95.130 | 0 | 293 | %15,8 | 15,8 |
| oncelik | oncelik_acik | rep0_a1 | evet | 95.130 | 0 | 430 | %0,0 | 15,7 |
| oncelik | oncelik_acik | rep1_a0 | hayır | 95.130 | 0 | 381 | %10,5 | 16,7 |
| oncelik | oncelik_acik | rep1_a1 | hayır | 95.130 | 0 | 387 | %63,2 | 20,5 |
| oncelik | oncelik_acik | rep1_a2 | evet | 95.130 | 0 | 168 | %0,0 | 2,7 |
| oncelik | oncelik_acik | rep2_a0 | evet | 95.130 | 0 | 380 | %0,0 | 15,4 |
| oncelik | oncelik_kapali | rep0_a0 | hayır | 95.130 | 0 | 314 | %42,1 | 21,8 |
| oncelik | oncelik_kapali | rep0_a1 | hayır | 95.130 | 0 | 467 | %79,0 | 20,6 |
| oncelik | oncelik_kapali | rep0_a2 | evet | 95.130 | 0 | 273 | %0,0 | 2,1 |
| oncelik | oncelik_kapali | rep1_a0 | hayır | 95.130 | 0 | 295 | %73,7 | 19,1 |
| oncelik | oncelik_kapali | rep1_a1 | hayır | 95.130 | 0 | 369 | %10,5 | 16,6 |
| oncelik | oncelik_kapali | rep1_a2 | evet | 95.130 | 0 | 236 | %5,3 | 5,2 |
| oncelik | oncelik_kapali | rep2_a0 | hayır | 95.130 | 0 | 320 | %31,6 | 17,7 |
| oncelik | oncelik_kapali | rep2_a1 | evet | 95.130 | 0 | 476 | %5,3 | 15,9 |

*Geçersiz pencere: 30 sn'de VM dışı CPU > %18 ya da istemci gecikmesi > 10 ms; pay > %10 ise koşum bir kez yeniden (K28 #2). Kalibrasyon: adım 22 kuralı (koşum ortalaması).*
