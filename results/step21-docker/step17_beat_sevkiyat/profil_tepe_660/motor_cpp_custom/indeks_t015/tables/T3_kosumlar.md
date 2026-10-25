<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,1 | 0,81 | 430 ms | 941 ms | 353 | 4,1 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,2 | 0,82 | 628 ms | 1,35 sn | 502 | 7,4 | 12,2 |
| 2 | Geri basınç kapalı | evet | 0,2 | 0,82 | 555 ms | 1,16 sn | 429 | 6,0 | 0,9 |
| 3 | Geri basınç kapalı | evet | 0,2 | 0,82 | 596 ms | 1,19 sn | 445 | 4,9 | 0,9 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,80 | 458 ms | 1,00 sn | 380 | 7,5 | 11,5 |
| 5 | Doğrulama kapalı | evet | 0,1 | 0,80 | 419 ms | 898 ms | 341 | 4,9 | — |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
