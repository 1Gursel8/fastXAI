<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Spec'in bu mimari için tanımladığı ölçütler ve sonuçlar**

| Spec §4.1 ölçütü | Spec beklentisi | Ölçülen (geri basınç açık = sistem) |
|---|---|---|
| urgent_p95 (doğrulama açık ↔ kapalı) | Fark ihmal edilebilir | Tepe p95: kapalı 2,03 sn · açık+GB 1,88 sn · açık, GB yok 2,31 sn |
| verification_lag dağılımı | Çoğunluk son tarihin çok altında | p50 12,5 sn, p99 18,6 sn (ölçüm son tarihi 60 sn) |
| % verified within SLA | ~%100 | %100,0 |
| overdue_dispatch_count | Yüksekse kapasite yetersiz | 0 (aşırı yük senaryosunda %80,6) |
| batch_speedup | Toplu < tekil | 1,51× (adım 16 ölçümü; T4_maliyet) |
| Tepe CPU (yük kaydırma, spec §7 madde 9) | Doğrulama tepede CPU almamalı | Tepede toplam: kapalı 180 · açık+GB 180 · açık, GB yok 225 (çekirdek %'si) |

*Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB*
