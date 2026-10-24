<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Sevkiyat ve doğrulama (spec §4.1: verification_lag, % within SLA, overdue_dispatch_count)**

| Koşul | Doğrulanan | Gecikme p50 / p95 / p99 / en büyük (sn) | Son tarih içinde | Koşulsuz sevk | Geri basınçlı tur / tur | Ort. toplu iş boyutu | Tur süresi p50 / p99 (ms) | Atlanan tur (kilit) |
|---|---|---|---|---|---|---|---|---|
| Geri basınç açık (sistem) | 23.626 | 12,5 / 17,7 / 18,6 / 18,8 | %100,0 | 0 | 68 / 305 | 390 | 3,7 / 33,1 | 0 |
| Geri basınç kapalı | 23.626 | 0,8 / 1,4 / 1,5 / 1,5 | %100,0 | 0 | 0 / 294 | 201 | 4,4 / 10,4 | 0 |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB*
