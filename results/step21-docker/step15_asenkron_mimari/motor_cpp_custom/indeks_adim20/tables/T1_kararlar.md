<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 15 kararları (ILERLEME.md → K18)**

| Soru | Karar (kullanıcı) | Gerekçe |
|---|---|---|
| Docker'a ne zaman? | Sonra (adım 21); şimdilik yerel | Önce yerelde çalıştırıp kontrol |
| Sonuç deposu nerede? | Broker Redis + TTL | LRU kaydı sessizce silerdi; noeviction hata verir |
| Dedup şimdi mi? | Şimdi, kapatılabilir | Cache Redis'in tek görevi |
| Senkron yol? | Config seçeneği (explain_mode) | Referans ölçüm, Redis'siz çalışma |
| TTL? | 48 saat | Doğrulama süre sınırı 24 sa + pay |
| Worker havuzu? | N ayrı solo süreç | macOS'ta prefork çalışmıyor; Docker'daki --scale modeliyle aynı |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
