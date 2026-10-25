<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 21'de bulunan ve düzeltilen sorunlar**

| Hata / sorun | Nasıl bulundu | Etkisi | Düzeltme |
|---|---|---|---|
| Koşucu çıktıları kol klasörüne koymuyordu (kol değişkeni içe aktarmada sabitleniyordu) | İlk 3 işten sonra çıktı ağacı kontrolü | İki indeksin çevrimdışı sonucu aynı dosyanın üstüne yazıldı | step_dirs kolu her çağrıda okur; test eklendi; plan baştan koşuldu |
| Adım 17 rapor şablonu yalnızca yerelde olan aşırı yük verisini bekliyordu | 4 sevkiyat işi rc=1 | Ölçüm verisi tam; rapor adımı düştü | Şablon veri yoksa o bölümü atlar; kayda gerekçeli not |
| Konteynerde 2 test düştü: git yok; referans `x ** 2` (glibc pow) ↔ sistem `x * x` | Docker'da test paketi | Test kodu platforma bağlıydı; sistem kodu doğruydu | Test git yoksa atlanır; referans çarpmayla |
| Compose istemcisi POST yanıtında 'stage'i üst düzeyde arıyordu | İlk Compose doğrulaması (KeyError) | Hiçbir istek 'bekleyen' sayılmadı | explanation.stage okunur; sunucu süreleri de kaydedilir |
| Boru hattı denetimi, Linux modeli farklı çıkınca config kapılarıyla durdu | İlk denetim koşumu (rc=1) | Linux modelinin sistem sonucu alınamadı | Çevrimdışı değerlendirme o hattın kendi kapılarıyla |
