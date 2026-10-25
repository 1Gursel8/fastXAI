<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Çevrimdışı değerlendirme (adım 13, test) C++ ile: sunulan %57,9**

| Sütun | C++ = scipy (aynı süreç) | C++ = adım 13 dosyası | Dosyayla en büyük fark |
|---|---|---|---|
| SK_ID_CURR | 61.503 / 61.503 | 61.503 / 61.503 | — |
| decision | 61.503 / 61.503 | 61.503 / 61.503 | — |
| tree_kind | 61.503 / 61.503 | 61.503 / 61.503 | — |
| is_hit | 61.503 / 61.503 | 61.503 / 61.503 | — |
| is_served | 61.503 / 61.503 | 61.503 / 61.503 | — |
| centroid_id | 61.503 / 61.503 | 61.503 / 61.503 | — |
| squared_dist_rel | 61.503 / 61.503 | 61.503 / 61.503 | 0 |
| top1_match | 61.503 / 61.503 | 61.503 / 61.503 | 0 |
| top3_overlap | 61.503 / 61.503 | 61.503 / 61.503 | 0 |
| cosine | 61.503 / 61.503 | 61.503 / 61.503 | 0 |
| kendall_tau | 61.503 / 61.503 | 61.503 / 61.503 | 0 |
| rmse | 61.503 / 61.503 | 61.503 / 61.503 | 0 |

*Kayıtlı dosya float_precision='round_trip' ile okunuyor: pandas'ın varsayılan ayrıştırıcısı son hanede 1 birim hata yapıyordu (ilk ölçümde görünen 'farkların' tamamı buydu). · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
