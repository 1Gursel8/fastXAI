<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 18'de bulunan ve düzeltilen sorunlar**

| Hata / sorun | Nasıl bulundu | Etkisi | Düzeltme |
|---|---|---|---|
| Çevrimdışı uyumda kosinüs, RMSE ve göreli mesafe kayıtlı adım 13 dosyasıyla 'farklı' | Kısa deneme ve ilk tam ölçüm (5.898 / 57.397 / 22.887 satır) | Motor hatası sanılabilirdi; ilk açıklama ('TreeSHAP yeniden hesaplandı') yanlıştı | Kaynak pandas'ın hızlı CSV ayrıştırıcısı (son hane): round_trip ile okununca hepsi eşit |
| 'Bizim dışımızdaki CPU' negatif çıkıyordu | Kısa deneme (tur 0,5 sn, 0,25 sn'lik örnekler) | Arka plan denetimi anlamsızdı | Tur başı/sonu CPU süresi farkıyla hesaplanıyor |
| Bayraksız derlemede kareli mesafe son hanede farklı (FMA birleştirmesi) | Ön deneme (ölçüm öncesi) | Bit düzeyinde parite bozulur; eşik sınırında hit/miss değişebilir | -ffp-contract=off zorunlu; ölçümle gösterildi (F3), test var |
| conftest.py, cmake yoksa test oturumunu çökertiyordu | Adım sonrası kontrol | Yeni makinede hiçbir test koşmazdı | Uyarı + C++ testleri atlanır; kod hatası yine yükseltilir |
| Router parite testi global config'i hata durumunda geri yüklemiyordu | Adım sonrası kontrol | Sonraki testler yanlış motorla koşabilirdi | try/finally |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
