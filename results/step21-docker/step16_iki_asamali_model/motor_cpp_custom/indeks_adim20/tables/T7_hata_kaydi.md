<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 16'da bulunan ve düzeltilen hatalar**

| Hata | Nasıl bulundu | Etkisi | Düzeltme |
|---|---|---|---|
| Sürüm uyuşmazlığı ayrımı numpy dizili sözlükleri karşılaştırıyordu | Kod yazılırken (çalıştırmadan önce) | Doğrulama görevi çalışma anında hata verirdi | İndeksle ayırma |
| Doğrulama worker'ı benchmark paketini bulamadı | Gerçek worker testi (test_real_verify_worker…) | Doğrulama hiç çalışmazdı | Metrikler app/core/'a taşındı (çalışan sistem ölçüm koduna bağlı olmamalı) |
| Worker 'hazır mı' denetimi eski log satırlarını okuyordu (adım 15) | Kod incelemesi | Bekleme, worker hazır olmadan bitebilirdi | Yalnızca yeni log satırlarına bakılıyor |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
