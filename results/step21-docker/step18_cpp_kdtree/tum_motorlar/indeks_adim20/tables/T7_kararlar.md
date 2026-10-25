<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 18 kararları (ILERLEME.md → K22)**

| Soru | Karar | Gerekçe |
|---|---|---|
| C++ modülü nasıl derlensin? | CMake (öneri ağacındaki gibi) + tek komutlu yardımcı (build_cpp) | Proje önerisinin dosya ağacı; Docker'da (adım 21) aynı komut |
| Adım 18'de C++'a ne taşınsın? | Yalnızca KD-Tree araması (kullanıcı sordu, öneri üzerine) | Kümeleme kurulumda bir kez (~3,5 sn / ~24 sn kurulum); sorgu hızına etkisi yok. Gerekirse adım 22'de |
| Ağaç noktaları nasıl tutsun? | Kurulumda yaprak sırasına göre bir kez kopya (~2 MB) | Yaprak taraması ardışık bellek okur; sorgular kopyasız; ağaç numpy dizisinden bağımsız |
| Ölçüm ve çıktı planı | Parite + derleme bayrağı + ilk hız + çevrimdışı uyum | Tam üç yönlü karşılaştırma adım 19'da |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
