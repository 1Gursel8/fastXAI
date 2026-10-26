# Adım 22 — Bütün bileşen ve sistem karşılaştırmaları, ideal Fast-XAI

Ayrıntılı anlatım: [ILERLEME.md → Adım 22](../../mdDosyalari/ILERLEME.md); kararlar K27 ve [verilenKararlarAdim22.md](../../mdDosyalari/verilenKararlarAdim22.md). Görseller: `.venv/bin/python -m benchmark.generate_reports step22`.

| Alt klasör | Konu | Grafik | Tablo |
|---|---|---|---|
| [`bilesenler/`](bilesenler/README.md) | Bileşen taramaları (çevrimdışı, val): d, öznitelik kolları, ölçek, havuz, sınır kapısı, kapı kuralı, birleşimler | 10 | 3 |
| [`ideal_secim/`](ideal_secim/README.md) | İdeal Fast-XAI'nin seçimi (K27 #1) ve adım 20 sistemiyle karşılaştırma (val, test) | 2 | 3 |
| [`uzay_yontemleri/`](uzay_yontemleri/README.md) | Öznitelik uzaylarının A / B / D yöntemleriyle karşılaştırması | 2 | 1 |
| [`doygunluk/`](doygunluk/README.md) | İndeks büyüklüğü ↔ isabet (spec §7.1) | 1 | 1 |
| [`epsilon/`](epsilon/README.md) | ε-yaklaşık arama (ideal indeks) | 1 | 1 |
| [`toplu_islem/`](toplu_islem/README.md) | Toplu TreeSHAP kazancı | 1 | 1 |
| [`dogrulama/`](dogrulama/README.md) | Doğrulama oranı × strateji, düzeltme süresi | 3 | 1 |
| [`model_tohumu/`](model_tohumu/README.md) | Model yeniden eğitim oynaklığı | 1 | 1 |
| [`sistem/`](sistem/README.md) | S1 / S2 / S3 yük karşılaştırması (Docker), geri basınç, Redis AOF, worker havuzu | 10 | 7 |
| [`motor_tekrari/`](motor_tekrari/README.md) | K24 tekrarı: ideal indeksle motor ve leaf_size seçimi (adım 19 ölçümü; D8) | 8 | 8 |
