<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 20'de bulunan ve düzeltilen sorunlar**

| Hata / sorun | Nasıl bulundu | Etkisi | Düzeltme |
|---|---|---|---|
| Config'e yazılacak T (4 hane) ile kapının ölçüldüğü T (yuvarlanmamış) farklıydı | Kod incelemesi (tam ölçüm başladıktan 4 dk sonra) | Config'teki kapı ölçülen indeksle tutmayabilirdi | Yuvarlanmış T ayrıca değerlendirilir; ölçüm baştan koşuldu |
| Sonuç noktası 'memo(x) and cache[x]' ile alınıyordu | Kod incelemesi (kısa denemeden sonra) | Kayıp 0 çıkarsa sonuç yerine 0 dönerdi | Ayrı iki satır |
| Markdown tablolarında çok satırlı başlık tabloyu bozuyordu | Adım 20 tablolarının kontrolü | Adım 9–19'un 21 tablosu da bozuktu (PNG'ler doğru) | report_style.table_md düzeltildi, bütün adımlar yeniden üretildi (PNG'ler bayt düzeyinde aynı) |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeksi_kendisi_kurar*
