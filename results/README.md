# Rapor çıktıları (`results/`)

Raporda kullanılacak bütün görseller (grafik ve tablo PNG'leri), tabloların Markdown hâlleri ve bunların
üretildiği veri. Kural (kullanıcı kararı, adım 16; ILERLEME.md K19): her karşılaştırma ve her bulgu bir
PNG olarak görselleştirilir; görseller yalnızca `data/` altındaki kayıtlı veriden
`benchmark/generate_reports.py` ile üretilir.

| Klasör | Konu | Grafik | Tablo |
|---|---|---|---|
| [`step09_hipotez_testi/`](step09_hipotez_testi/README.md) | Adım 9 — Temel hipotez testi: rapor çıktıları | 7 | 5 |
| [`step13_cevrimdisi_dogruluk/`](step13_cevrimdisi_dogruluk/README.md) | Adım 13 — Çevrimdışı doğruluk ölçümü (test kümesi): rapor çıktıları | 8 | 6 |
| [`step15_asenkron_mimari/`](step15_asenkron_mimari/README.md) | Adım 15 — Celery, iki Redis ve msgpack: asenkron mimari, rapor çıktıları | 8 | 6 |
| [`step16_iki_asamali_model/`](step16_iki_asamali_model/README.md) | Adım 16 — İki aşamalı açıklama modeli: rapor çıktıları | 9 | 7 |
| [`step17_beat_sevkiyat/`](step17_beat_sevkiyat/README.md) | Adım 17 — Kilitli periyodik doğrulama sevkiyatı (Beat, geri basınç, son tarih): rapor çıktıları | 10 | 8 |
| [`step18_cpp_kdtree/`](step18_cpp_kdtree/README.md) | Adım 18 — C++ KD-Tree motoru ve pybind11: rapor çıktıları | 7 | 8 |
| [`step19_motor_karsilastirma/`](step19_motor_karsilastirma/README.md) | Adım 19 — Üç yönlü KD-Tree motor karşılaştırması ve motor seçimi: rapor çıktıları | 8 | 8 |
| [`step20_esik_optimizasyonu/`](step20_esik_optimizasyonu/README.md) | Adım 20 — Golden-section eşik optimizasyonu (C++): rapor çıktıları | 18 | 19 |
| [`step21-docker/`](step21-docker/README.md) | Adım 21 — Docker'da tekrarlanan ölçümler (yerel ölçümlerden ayrı) | 174 | 167 |
| [`step22_karsilastirmalar/`](step22_karsilastirmalar/README.md) | Adım 22 — Bütün bileşen ve sistem karşılaştırmaları, ideal Fast-XAI | 39 | 27 |
| [`step23_eski_v1/`](step23_eski_v1/README.md) | Adım 23 — Uçtan uca uzun koşum ve doğrulamada sınıra-yakınlık önceliği | 13 | 10 |
| [`step23_uctan_uca/`](step23_uctan_uca/README.md) | Adım 23 — Uçtan uca yük ölçümleri (K30) ve doğrulamada sınıra-yakınlık önceliği | 13 | 9 |
| [`step24_site/`](step24_site/README.md) | Adım 24 — Arayüzün (Streamlit) ekran görüntüleri | 26 | 0 |

Her klasörde: `figures/` (grafikler), `tables/` (tablolar: PNG + Markdown), `data/` (veri + koşullar),
`README.md` (her çıktının ne gösterdiği ve rapordaki önerilen yeri). İstisna: `step24_site/` arayüzün ekran
görüntüleri (klasör kökünde; çalışan siteden alınır, kayıtlı veriden değil).
