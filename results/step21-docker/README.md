# Adım 21 — Docker'da tekrarlanan ölçümler (yerel ölçümlerden ayrı)

Bu klasör, adım 21'de Docker Compose kurulduktan sonra konteynerlerde **yeniden yapılan** ölçümlerin çıktıları içindir
(kullanıcı kararı K23: adım 14–20'nin bütün ölçümleri Docker'da tekrarlanır). Yerel ölçümler `results/stepNN_…`
klasörlerinde kalır ve buraya karışmaz; Docker çıktılarının hepsi bu tek klasörde (kullanıcı isteği, adım 19 sonrası).

Yapı (adım 21'de doldurulacak):

```
results/step21-docker/
├── README.md                      # bu dosya; adım 21'de içerik dizini olur
├── <orijinal adım klasörü>/       # ör. step17_beat_sevkiyat/, step18_cpp_kdtree/, step19_motor_karsilastirma/
│   ├── data/                      # yalnızca Docker ölçümünün verisi + koşulları (imaj, cpus/mem sınırları, derleyici)
│   ├── figures/
│   └── tables/
└── karsilastirma/                 # yerel ↔ Docker: results/<adım>/data ile results/step21-docker/<adım>/data birlikte okunur
    ├── data/
    ├── figures/
    └── tables/
```

Kurallar `results/` ile aynı (K19 §3): görseller yalnızca kayıtlı veriden `benchmark/generate_reports.py` ile üretilir,
her ölçümün veri + tablo + grafik çıktısı vardır, ölçüm protokolü (adım 17: arka plan denetimi, geçerlilik, uyku
engeli) Docker'da da uygulanır. Ayrıntı: `mdDosyalari/ILERLEME.md` → K23.
