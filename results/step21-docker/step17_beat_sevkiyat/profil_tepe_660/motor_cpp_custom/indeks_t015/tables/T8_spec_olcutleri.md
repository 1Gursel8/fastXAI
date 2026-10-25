<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Spec'in bu mimari için tanımladığı ölçütler ve sonuçlar**

| Spec §4.1 ölçütü | Spec beklentisi | Ölçülen (geri basınç açık = sistem) |
|---|---|---|
| urgent_p95 (doğrulama açık ↔ kapalı) | Fark ihmal edilebilir | Tepe p95: kapalı 916 ms · açık+GB 1,16 sn · açık, GB yok 1,17 sn |
| verification_lag dağılımı | Çoğunluk son tarihin çok altında | p50 11,8 sn, p99 17,5 sn (ölçüm son tarihi 60 sn) |
| % verified within SLA | ~%100 | %100,0 |
| overdue_dispatch_count | Yüksekse kapasite yetersiz | 0 |
| batch_speedup | Toplu < tekil | 1,51× (adım 16 ölçümü; T4_maliyet) |
| Tepe CPU (yük kaydırma, spec §7 madde 9) | Doğrulama tepede CPU almamalı | Tepede toplam: kapalı 193 · açık+GB 194 · açık, GB yok 244 (çekirdek %'si) |

*Profil: 20 sn × 100/sn → 15 sn × 660/sn → 25 sn × 100/sn → 15 sn × 660/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
