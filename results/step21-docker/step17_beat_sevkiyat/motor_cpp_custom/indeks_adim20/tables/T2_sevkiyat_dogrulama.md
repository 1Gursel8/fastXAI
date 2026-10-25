<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sevkiyat ve doğrulama (spec §4.1: verification_lag, % within SLA, overdue_dispatch_count)**

| Koşul | Doğrulanan | Gecikme p50 / p95 / p99 / en büyük (sn) | Son tarih içinde | Koşulsuz sevk | Geri basınçlı tur / tur | Ort. toplu iş boyutu | Tur süresi p50 / p99 (ms) | Atlanan tur (kilit) |
|---|---|---|---|---|---|---|---|---|
| Geri basınç açık (sistem) | 30.140 | 0,9 / 1,5 / 1,6 / 1,6 | %100,0 | 0 | 0 / 294 | 258 | 4,0 / 11,6 | 0 |
| Geri basınç kapalı | 30.140 | 0,9 / 1,5 / 1,6 / 1,6 | %100,0 | 0 | 0 / 294 | 258 | 3,9 / 10,4 | 0 |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
