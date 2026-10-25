<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,1 | 0,92 | 488 ms | 994 ms | 372 | 6,6 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,2 | 0,91 | 463 ms | 983 ms | 354 | 4,5 | 11,6 |
| 2 | Geri basınç kapalı | evet | 0,2 | 0,93 | 656 ms | 1,34 sn | 491 | 4,2 | 0,9 |
| 3 | Geri basınç kapalı | evet | 0,2 | 0,94 | 687 ms | 1,34 sn | 489 | 4,4 | 0,9 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,92 | 566 ms | 1,10 sn | 397 | 4,6 | 11,1 |
| 5 | Doğrulama kapalı | evet | 0,2 | 0,92 | 505 ms | 1,03 sn | 383 | 4,3 | — |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_scipy/indeks_t015*
