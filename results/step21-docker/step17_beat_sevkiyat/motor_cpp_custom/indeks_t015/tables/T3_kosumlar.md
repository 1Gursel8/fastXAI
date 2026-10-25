<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 0,2 | 0,81 | 12 ms | 46 ms | 18 | 6,1 | — |
| 1 | Geri basınç açık (sistem) | evet | 0,1 | 0,82 | 18 ms | 85 ms | 31 | 5,1 | 0,9 |
| 2 | Geri basınç kapalı | evet | 0,2 | 0,82 | 21 ms | 59 ms | 26 | 2,3 | 0,8 |
| 3 | Geri basınç kapalı | evet | 0,2 | 0,83 | 24 ms | 81 ms | 32 | 5,0 | 0,8 |
| 4 | Geri basınç açık (sistem) | evet | 0,2 | 0,82 | 20 ms | 56 ms | 26 | 3,9 | 0,9 |
| 5 | Doğrulama kapalı | evet | -0,0 | 0,83 | 27 ms | 194 ms | 74 | 4,7 | — |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
