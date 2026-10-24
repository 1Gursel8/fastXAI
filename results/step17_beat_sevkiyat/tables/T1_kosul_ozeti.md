<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 — koşul özeti (geçerli koşumlar birlikte)**

| Koşul | İlk yanıt p50 / p99 (ms) | Acil hat, tepe: hazır olma p50 / p95 / p99 | En büyük acil kuyruk | Acil TreeSHAP p50 (ms) | Ulaşılan tepe hızı (istek/sn) | Dış CPU (sistem %) |
|---|---|---|---|---|---|---|
| Doğrulama kapalı | 1,08 / 2,16 | 1,03 sn / 2,03 sn / 2,23 sn | 695 | 2,09 | 601 | 2,1 |
| Geri basınç açık (sistem) | 1,06 / 2,04 | 1,01 sn / 1,88 sn / 2,04 sn | 644 | 2,08 | 600 | 1,4 |
| Geri basınç kapalı | 1,08 / 2,13 | 1,23 sn / 2,31 sn / 2,44 sn | 760 | 2,14 | 600 | 2,5 |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB*
