<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 — koşul özeti (geçerli koşumlar birlikte)**

| Koşul | İlk yanıt p50 / p99 (ms) | Acil hat, tepe: hazır olma p50 / p95 / p99 | En büyük acil kuyruk | Acil TreeSHAP p50 (ms) | Ulaşılan tepe hızı (istek/sn) | Dış CPU (sistem %) |
|---|---|---|---|---|---|---|
| Doğrulama kapalı | 0,92 / 2,14 | 495 ms / 1,02 sn / 1,06 sn | 383 | 2,04 | 660 | 0,1 |
| Geri basınç açık (sistem) | 0,92 / 2,10 | 532 ms / 1,07 sn / 1,12 sn | 397 | 2,04 | 660 | 0,2 |
| Geri basınç kapalı | 0,94 / 2,08 | 669 ms / 1,34 sn / 1,39 sn | 491 | 2,10 | 660 | 0,2 |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_scipy/indeks_t015*
