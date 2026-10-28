<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Öncelik koşumları: acil hat etkileniyor mu?**

| Koşul | Tekrar | Geçerli | İstek | Hata | Yeniden deneme | Sunulan | Sınıra yakın (sunulan) | Etiket uyumu | Tepe ilk yanıt p95 ms | Tepe hazır p95 ms | Bekleyen en çok | Tepe TreeSHAP ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| öncelik açık (adım 23) | rep0 | evet | 95.130 | 0 | 430 | %81,7 | %10,1 | %100,00 | 13,2 | 13,2 | 37.854 | 2,59 |
| öncelik açık (adım 23) | rep1 | evet | 95.130 | 0 | 168 | %81,7 | %10,1 | %100,00 | 4,6 | 5,8 | 37.804 | 2,46 |
| öncelik açık (adım 23) | rep2 | evet | 95.130 | 0 | 380 | %81,7 | %10,1 | %100,00 | 17,6 | 17,2 | 37.792 | 2,63 |
| öncelik kapalı (adım 16–22) | rep0 | evet | 95.130 | 0 | 273 | %81,7 | %10,1 | — | 7,1 | 8,0 | 37.734 | 2,53 |
| öncelik kapalı (adım 16–22) | rep1 | evet | 95.130 | 0 | 236 | %81,7 | %10,1 | — | 4,7 | 5,9 | 37.908 | 2,48 |
| öncelik kapalı (adım 16–22) | rep2 | evet | 95.130 | 0 | 476 | %81,7 | %10,1 | — | 31,4 | 29,6 | 37.982 | 2,67 |

*Etiket uyumu: sunucunun öncelik etiketi (tam p) ↔ istemcinin 6 haneli p'den bandı (yalnızca öncelik açık).*
