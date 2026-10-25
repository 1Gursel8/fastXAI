<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 20 kararları (ILERLEME.md → K25)**

| Soru | Karar (kullanıcı) | Gerekçe |
|---|---|---|
| Kayıp ne olsun? | Hedefli kapsam: L(T) = −served_rate; her T'de kapı val'de yeniden seçilir | Spec kaybı (Hata − İsabet) hit %99,7'de eşiği kapsam/tutarsızlık ödünleşimine bağlamıyor; K15 ile aynı ölçüt |
| Eşik değişince indeks? | İkisi de: ana deney yeniden kurar, ek deney indeksi sabit tutar | Sistemde kümeleme eşiği = 0,5·T (K14); ek deney kazancın kaynağını ayırır |
| Ağaç başına ayrı eşik mi? | Ağaç başına (dual_threshold) | Ağaçlar bağımsız (K15 deseni); tek ortak eşik ızgarada karşılaştırılır |
| Sonuç nasıl uygulansın? | Config'e elle; dynamic_threshold: false | Kurulum hızlı ve belirlenimci (K15/K24 deseni); dinamik yol kodda ve testte |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
