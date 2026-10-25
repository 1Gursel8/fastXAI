<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 — koşul özeti (geçerli koşumlar birlikte)**

| Koşul | İlk yanıt p50 / p99 (ms) | Acil hat, tepe: hazır olma p50 / p95 / p99 | En büyük acil kuyruk | Acil TreeSHAP p50 (ms) | Ulaşılan tepe hızı (istek/sn) | Dış CPU (sistem %) |
|---|---|---|---|---|---|---|
| Doğrulama kapalı | 0,81 / 2,01 | 427 ms / 916 ms / 984 ms | 353 | 2,03 | 660 | 0,1 |
| Geri basınç açık (sistem) | 0,81 / 2,04 | 531 ms / 1,16 sn / 1,43 sn | 502 | 2,04 | 660 | 0,2 |
| Geri basınç kapalı | 0,82 / 1,93 | 576 ms / 1,17 sn / 1,25 sn | 445 | 2,08 | 660 | 0,2 |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
