<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,2 | 0,92 | 4,61 ms | 11 ms | 6 | 5,5 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,2 | 0,94 | 4,95 ms | 14 ms | 7 | 4,7 | 0,9 |
| 2 | Geri basınç kapalı | evet | 0,2 | 0,94 | 4,94 ms | 14 ms | 15 | 5,1 | 0,9 |
| 3 | Geri basınç kapalı | evet | 0,2 | 0,95 | 4,99 ms | 14 ms | 5 | 6,2 | 0,9 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,96 | 5,20 ms | 17 ms | 11 | 5,7 | 0,9 |
| 5 | Doğrulama kapalı | evet | 0,1 | 0,94 | 4,72 ms | 11 ms | 4 | 3,8 | — |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
