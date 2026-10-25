<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 — koşul özeti (geçerli koşumlar birlikte)**

| Koşul | İlk yanıt p50 / p99 (ms) | Acil hat, tepe: hazır olma p50 / p95 / p99 | En büyük acil kuyruk | Acil TreeSHAP p50 (ms) | Ulaşılan tepe hızı (istek/sn) | Dış CPU (sistem %) |
|---|---|---|---|---|---|---|
| Doğrulama kapalı | 0,94 / 2,22 | 18 ms / 64 ms / 88 ms | 34 | 2,05 | 600 | 0,0 |
| Geri basınç açık (sistem) | 0,96 / 2,22 | 44 ms / 251 ms / 279 ms | 96 | 2,10 | 600 | 0,2 |
| Geri basınç kapalı | 0,95 / 2,16 | 45 ms / 289 ms / 341 ms | 116 | 2,11 | 600 | 0,2 |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
