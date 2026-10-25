# Adım 16 — İki aşamalı açıklama modeli: rapor çıktıları

Üretim: `.venv/bin/python -m benchmark.verification_check` (ölçüm + bu çıktılar) ya da yalnızca görseller için
`.venv/bin/python -m benchmark.generate_reports step16`. Koşullar: 3.000 test başvurusu · 4 acil + 1 doğrulama worker'ı · toplu boyut 500 · Apple M1, 8 GB · model 5b67348379f3.
Ayrıntılı anlatım: [ILERLEME.md → Adım 16](../../mdDosyalari/ILERLEME.md), kararlar: K20.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_akis_semasi.png` | İsteğin iki aşamalı modeldeki yolu: ön açıklama → doğrulama kaydı → sevkiyat → toplu doğrulama → GET | Yöntem / mimari |
| `F2_canli_cevrimdisi_tutarsizlik.png` | Gruplara göre canlı kritik tutarsızlık ve aynı başvurularda adım 13 sonucu; kapı hedefi | Bulgular: canlı denetim doğru ölçüyor |
| `F3_parite_matrisi.png` | Her başvuruda "ana neden değişti mi?" canlı ↔ çevrimdışı (2×2) | Doğrulama: uyum %100 |
| `F4_ana_neden_gecisleri.png` | Bildirim üretilen başvurularda gösterilen ana neden → gerçek ana neden | Tartışma: hangi nedenler yer değiştiriyor |
| `F5_benzerlik_dagilimlari.png` | Ana neden değişen/değişmeyenlerde kosinüs ve Kendall τ dağılımı | Bulgular: tutarsızlığın niteliği |
| `F6_dogrulama_orani_odunlesimi.png` | Doğrulama oranı ↔ doğrulama işi ve düzeltilmeden kalan yanlış ana neden | Ödünleşim (spec: hukuki güvence ↔ maliyet) |
| `F7_orneklem_yansizlik.png` | Düşük oranda örneklemden tahmin ve %95 güven aralığı ↔ gerçek oran | K17: denetim değeri |
| `F8_maliyet.png` | Tekil ↔ toplu TreeSHAP; ön açıklama yanıtı doğrulama kaydıyla ↔ kayıtsız | Maliyet |
| `F9_is_hacmi.png` | İsteklerin nereye gittiği (sunulan, doğrulanan, bildirim, acil kuyruk) | Sistem davranışı |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_olcum_ozeti` | Sayılar, uyum, canlı tutarsızlık, bildirim |
| `T2_canli_tutarsizlik` | Gruplara göre canlı ↔ çevrimdışı tutarsızlık, ilk-3, kosinüs |
| `T3_dogrulama_orani` | Oran → tahmin (GA), gerçek, düzeltilmeden kalan, maliyet |
| `T4_maliyet` | TreeSHAP tekil/toplu, yanıt süresi, işleme hızı |
| `T5_bildirim_maliyeti` | Bildirim akışının broker Redis'e maliyeti (kullanıcı sorusu) |
| `T6_kararlar` | Adım 16'nın kararları (soru → karar → gerekçe) |
| `T7_hata_kaydi` | Bulunan ve düzeltilen hatalar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step16_verification.csv` | Her doğrulama: ağaç, sınır bandı, canlı ve çevrimdışı tutarsızlık ölçüleri, ana nedenin eski/yeni hâli, toplu iş, örnekleme sayısı |
| `step16_response_times.csv` | Ön açıklama yanıt süreleri (oran 0 ve 1) |
| `step16_treeshap_costs.csv` | Acil hattaki tekil ve doğrulamadaki toplu TreeSHAP süreleri |
| `step16_verification.json` | Özet, kırılımlar ve koşullar (makine, worker'lar, oran, toplu boyut, model sürümü, git commit) |
