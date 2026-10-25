<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Spec'in bu mimari için tanımladığı ölçütler ve sonuçlar**

| Spec §4.1 ölçütü | Spec beklentisi | Ölçülen (geri basınç açık = sistem) |
|---|---|---|
| urgent_p95 (doğrulama açık ↔ kapalı) | Fark ihmal edilebilir | Tepe p95: kapalı 10 ms · açık+GB 12 ms · açık, GB yok 13 ms |
| verification_lag dağılımı | Çoğunluk son tarihin çok altında | p50 0,9 sn, p99 1,6 sn (ölçüm son tarihi 60 sn) |
| % verified within SLA | ~%100 | %100,0 |
| overdue_dispatch_count | Yüksekse kapasite yetersiz | 0 |
| batch_speedup | Toplu < tekil | 1,51× (adım 16 ölçümü; T4_maliyet) |
| Tepe CPU (yük kaydırma, spec §7 madde 9) | Doğrulama tepede CPU almamalı | Tepede toplam: kapalı 169 · açık+GB 228 · açık, GB yok 228 (çekirdek %'si) |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
