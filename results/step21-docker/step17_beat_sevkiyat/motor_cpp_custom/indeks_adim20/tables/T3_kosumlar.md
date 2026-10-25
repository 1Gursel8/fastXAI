<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,0 | 0,82 | 4,50 ms | 11 ms | 3 | 4,7 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,2 | 0,83 | 4,70 ms | 12 ms | 4 | 2,9 | 0,9 |
| 2 | Geri basınç kapalı | evet | 0,3 | 0,83 | 4,71 ms | 12 ms | 5 | 5,3 | 0,9 |
| 3 | Geri basınç kapalı | evet | 0,3 | 0,83 | 4,70 ms | 13 ms | 8 | 3,0 | 0,9 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,83 | 4,75 ms | 12 ms | 4 | 4,7 | 0,9 |
| 5 | Doğrulama kapalı | evet | 0,1 | 0,82 | 4,45 ms | 10 ms | 4 | 2,2 | — |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
