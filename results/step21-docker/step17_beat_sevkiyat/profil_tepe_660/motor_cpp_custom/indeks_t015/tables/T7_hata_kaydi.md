<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17'de bulunan ve düzeltilen hatalar**

| Hata | Nasıl bulundu | Etkisi | Düzeltme |
|---|---|---|---|
| Ölçüm: doğrulama kapalı koşulda 'bitti mi?' denetimi olmayan doğrulamayı bekledi | Kısa deneme koşumu (CPU ortalaması tutarsızdı) | Koşul 120 sn zaman aşımına kadar sürdü; CPU ortalaması sulandı | Oran 0'da ön açıklamalar beklenmiyor |
| Ölçüm: özetin 'conditions' anahtarı koşul kaydını eziyordu | Kısa deneme çıktısı | JSON'da makine, profil, commit bilgisi kayboluyordu | Özet 'by_condition' adını aldı |
| Ölçüm: kilit özetindeki 'hepsi bir kez' bayrağı çift işlemeyi saymıyordu | Kısa deneme çıktısı (kilitsizde 6.000 çift, bayrak true) | Yanıltıcı özet | 'exactly_once' ayrı bayrak |
| Ölçüm tasarımı: ilk koşul sistematik olarak yavaş çıktı (sıra etkisi) | Kısa deneme: doğrulama kapalı, acil hatta en yavaş | Koşul farkı ile makinenin durumu karışıyordu | Koşullar iki kez, ters sırayla (ABC, CBA) koşuluyor |
| Özet: 'ulaşılan istek hızı' iki tekrarı üst üste sayıyordu | Tam ölçüm çıktısı (tepede 1.399 istek/sn) | Hız iki kat görünüyordu (ham veri doğru) | Koşum ve dilim başına hesap; özet ölçümsüz yeniden üretildi |
| Ölçüm sonunda çağrılan rapor üreticisi (step17) yazılmamıştı | Tam ölçüm ImportError ile bitti (veri yazıldıktan sonra) | Görsel, README ve belgeler üretilmeden kaldı (adım yarım) | reports_step17.step17 yazıldı, REPORTS'a eklendi, test eklendi |
| Koşullara 'commit'lenmemiş değişiklik yok' yazılıyordu (adım 16 betiğinde de) | İnceleme: kod commit'lenmemişken JSON'da false | Ölçümün hangi kodla yapıldığı yanlış görünüyordu | git depo kökünde çalıştırılıyor (report_style.git_info); ilk ölçümün kaydı düzeltildi |
| Ölçüm tasarımı: tepede acil hatta gelen iş (~382/sn) kapasiteyi (~300/sn) aşıyordu; son tarih (15 sn) aşırı yükten kısaydı | Tam ölçüm: geri basınç turların %73'ünde açık, %81 son tarihte | Geri basıncın yük kaydırması gözlenemedi | Tepe 600/sn × 15 sn, ölçüm son tarihi 60 sn |
| Koşumlar arasında dış arka plan yükü (ilk yorum 'ısınma' idi; yanlış) | İnceleme: sistem CPU'su − bizim süreçler; 3.–4. koşumda ~%43 | Koşul farkı dış yükle karışıyordu (aynı koşulun tekrarları 2–3 kat farklı) | Soğuma + boşta CPU kapısı; dış yükü yüksek koşum geçersiz, tekrarlanır; Redis CPU'su da izleniyor |
| Yeni ölçümün ilk denemesinde Mac uykuya geçti (pil, 1 dk sistem uykusu) | 2. koşum 18 dk'da başladı; pmset günlüğü: Idle Sleep | Uyku süresi ölçüme karışırdı; deneme durduruldu | caffeinate -dimu altında ölçüm; anlık görüntü boşluğu > 2 sn olan koşum geçersiz |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
