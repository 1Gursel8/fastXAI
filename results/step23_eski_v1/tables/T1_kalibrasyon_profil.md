<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kalibrasyon (kapalı döngü, 200 kullanıcı, 25 sn) ve seçilen profiller**

| Ölçüm | Değer (istek/sn) | Sunulan pay | Geçerli |
|---|---|---|---|
| S2api4 | 721 | %0,0 | evet |
| S3api4 | 1519 | %81,6 | evet |
| Profil (uzun koşum) | döngü 30 dk × 4 (durgun 810 sn, tepe 180 sn, durgun 810 sn) · durgun 36/sn, tepe 865/sn |  |  |
| Profil (öncelik ölçümü) | döngü 9 dk × 1 (durgun 60 sn, tepe 180 sn, durgun 330 sn) · durgun 36/sn, tepe 865/sn |  |  |
| Ortalama hız | 77,5/sn |  |  |
| S1 süreç başına sonuç deposu (D9) | 18.600 |  |  |

*C = S2api4'ün iş hızı; tepe = min(1,2C; API tavanı × 0,8); durgun 0,05C; tepe süresi broker bellek bütçesiyle (verilenKararlarAdim23 D8)*
