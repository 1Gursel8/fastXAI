<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)**

| # | Koşul | Geçerli | Dış CPU (%) | İlk yanıt p50 (ms) | Acil, tepe p50 | Acil, tepe p95 | En büyük acil kuyruk | İstemci gecikmesi ort. (ms) | Doğrulama p50 (sn) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | Doğrulama kapalı | evet | 2,6 | 1,13 | 1,18 sn | 2,17 sn | 695 | 0,9 | — |
| 1 | Geri basınç açık (sistem) | evet | 1,7 | 1,06 | 969 ms | 1,82 sn | 589 | 1,1 | 12,4 |
| 2 | Geri basınç kapalı | evet | 2,9 | 1,08 | 1,22 sn | 2,25 sn | 704 | 1,4 | 0,8 |
| 3 | Geri basınç kapalı | evet | 2,1 | 1,09 | 1,28 sn | 2,39 sn | 760 | 1,5 | 0,8 |
| 4 | Geri basınç açık (sistem) | evet | 1,1 | 1,06 | 1,03 sn | 1,99 sn | 644 | 1,3 | 12,5 |
| 5 | Doğrulama kapalı | evet | 1,7 | 1,06 | 948 ms | 1,78 sn | 583 | 1,0 | — |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB*
