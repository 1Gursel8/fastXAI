<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sevkiyat ve doğrulama (spec §4.1: verification_lag, % within SLA, overdue_dispatch_count)**

| Koşul | Doğrulanan | Gecikme p50 / p95 / p99 / en büyük (sn) | Son tarih içinde | Koşulsuz sevk | Geri basınçlı tur / tur | Ort. toplu iş boyutu | Tur süresi p50 / p99 (ms) | Atlanan tur (kilit) |
|---|---|---|---|---|---|---|---|---|
| Geri basınç açık (sistem) | 25.236 | 11,8 / 16,7 / 17,5 / 17,8 | %100,0 | 0 | 63 / 294 | 383 | 2,5 / 28,0 | 0 |
| Geri basınç kapalı | 25.236 | 0,9 / 1,4 / 1,5 / 1,6 | %100,0 | 0 | 0 / 294 | 222 | 2,9 / 8,5 | 0 |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
