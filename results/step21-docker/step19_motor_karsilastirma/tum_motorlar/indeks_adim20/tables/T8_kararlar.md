<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 19 kararları (ILERLEME.md → K24)**

| Soru | Karar (kullanıcı) | Gerekçe |
|---|---|---|
| Motor seçimi hangi ölçütle? | Tekil sorgu p50 + p99 kısıtı | API'nin yolu tekil sorgu; p99 diğerlerinden kötü olmamalı; parite %100 (adım 18). Spec §7.4: en düşük süre |
| leaf_size taraması | 1–256; seçilen config'e yazılır | leaf_size sonucu değiştirmez (parite), yalnızca hızı; saf Python yalnızca 8, 32, 128 |
| Ek ölçümler | Yalın cKDTree, hit/miss kırılımı, uçtan uca API, ε-yaklaşık arama | Farkın kaynağı, dağılımın nedeni, kullanıcıya etkisi, hız ↔ doğruluk (sistem ε = 0 kalır) |
| Hangi sorgularla? | val ile seç, test ile raporla | Veri kuralıyla tutarlı (K10/K15) |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
