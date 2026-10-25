<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,0 | 0,94 | 18 ms | 60 ms | 23 | 9,2 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,2 | 0,96 | 69 ms | 265 ms | 96 | 5,2 | 1,1 |
| 2 | Geri basınç kapalı | evet | 0,3 | 0,96 | 72 ms | 307 ms | 116 | 8,5 | 0,8 |
| 3 | Geri basınç kapalı | evet | 0,1 | 0,95 | 32 ms | 126 ms | 63 | 3,8 | 0,8 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,95 | 30 ms | 79 ms | 35 | 5,4 | 0,9 |
| 5 | Doğrulama kapalı | evet | 0,0 | 0,94 | 18 ms | 70 ms | 34 | 5,9 | — |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
