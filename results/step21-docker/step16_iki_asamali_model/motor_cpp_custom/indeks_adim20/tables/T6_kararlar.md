<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 16 kararları (ILERLEME.md → K20)**

| Soru | Karar (kullanıcı) | Gerekçe |
|---|---|---|
| Adım 16 ile 17'nin sınırı | Nihai yapı + basit sevkiyat | Kayıtlar spec'in son yapısına (sıralı küme) yazılır; adım 17 yalnızca sevkiyatı değiştirir |
| was_updated ne zaman true? | Ana neden değişince | Kritik tutarsızlıkla aynı; ilk-3 kümesi tanımı sunulanların ~%87'sinde bildirim üretirdi |
| Örnekleme (oran < 1) | Başvuru içeriğinin özeti | Deterministik, iç içe (0,1 ⊂ 0,25 ⊂ 0,5), süreçler arası durum yok |
| Bildirim kanalı | Broker'da olay akışı, aynı pipeline | XADD ~1 µs, ek gidiş-dönüş yok, istek yolunda değil (ölçüldü) |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
