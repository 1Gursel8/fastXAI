<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 — koşul özeti (geçerli koşumlar birlikte)**

| Koşul | İlk yanıt p50 / p99 (ms) | Acil hat, tepe: hazır olma p50 / p95 / p99 | En büyük acil kuyruk | Acil TreeSHAP p50 (ms) | Ulaşılan tepe hızı (istek/sn) | Dış CPU (sistem %) |
|---|---|---|---|---|---|---|
| Doğrulama kapalı | 0,82 / 2,56 | 4,47 ms / 10 ms / 14 ms | 4 | 2,04 | 600 | 0,0 |
| Geri basınç açık (sistem) | 0,83 / 2,46 | 4,73 ms / 12 ms / 17 ms | 4 | 2,11 | 600 | 0,2 |
| Geri basınç kapalı | 0,83 / 2,45 | 4,70 ms / 13 ms / 20 ms | 8 | 2,10 | 600 | 0,3 |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
