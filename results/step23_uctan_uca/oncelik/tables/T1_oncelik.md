<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama gecikmesi: öncelik açık ↔ kapalı (tekrarların ortalaması)**

| Koşul | Grup | Alt küme | n (ort.) | p50 sn | p95 sn | p99 sn | en çok sn | Çözülmeyen |
|---|---|---|---|---|---|---|---|---|
| öncelik açık (adım 23) | sınıra yakın | bütün | 7.828 | 3,3 | 5,6 | 5,9 | 6,1 | 0 |
| öncelik açık (adım 23) | sınıra yakın | ana nedeni değişen | 2.450 | 3,3 | 5,6 | 5,9 | 6,1 | 0 |
| öncelik açık (adım 23) | uzak | bütün | 69.896 | 102,3 | 190,4 | 193,0 | 194,6 | 0 |
| öncelik açık (adım 23) | uzak | ana nedeni değişen | 16.201 | 102,3 | 190,3 | 192,9 | 194,5 | 0 |
| öncelik açık (adım 23) | hepsi | bütün | 77.724 | 90,7 | 190,0 | 192,9 | 194,6 | 0 |
| öncelik açık (adım 23) | hepsi | ana nedeni değişen | 18.651 | 86,2 | 189,8 | 192,8 | 194,5 | 0 |
| öncelik kapalı (adım 16–22) | sınıra yakın | bütün | 7.828 | 85,8 | 186,0 | 189,0 | 190,8 | 0 |
| öncelik kapalı (adım 16–22) | sınıra yakın | ana nedeni değişen | 2.450 | 84,5 | 185,3 | 188,9 | 190,6 | 0 |
| öncelik kapalı (adım 16–22) | uzak | bütün | 69.896 | 86,0 | 186,1 | 189,0 | 190,8 | 0 |
| öncelik kapalı (adım 16–22) | uzak | ana nedeni değişen | 16.201 | 86,8 | 186,0 | 189,0 | 190,8 | 0 |
| öncelik kapalı (adım 16–22) | hepsi | bütün | 77.724 | 85,9 | 186,1 | 189,0 | 190,8 | 0 |
| öncelik kapalı (adım 16–22) | hepsi | ana nedeni değişen | 18.651 | 86,3 | 185,9 | 189,0 | 190,8 | 0 |

*Sınıra yakın: |logit(p) − logit(eşik)| < δ (K4), yanıttaki olasılıktan (D6).*
