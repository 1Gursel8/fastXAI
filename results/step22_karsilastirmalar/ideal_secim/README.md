# Adım 22 — İdeal Fast-XAI yapılandırmasının seçimi

Seçim ölçütü adımın başında kullanıcıyla tanımlandı (K27 #1). Seçim val'de; test yalnızca seçilen sistemin nihai raporu için. Üretim: `benchmark.ideal_selection select`.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_aday_secimi.png` | Adaylar: kapsam ↔ bellek, eşitlik bandı ve seçilen |
| `F2_once_sonra.png` | Adım 20 sistemi ↔ ideal: val ve test kapsam / tutarsızlık |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_adaylar` | Bütün kollar: aday mı, kapsam, Wilson üst sınırları, maliyet, seçim |
| `T2_ideal_yapilandirma` | Seçilen yapılandırmanın ayarları |
| `T3_once_sonra` | Adım 20 ↔ ideal, val ve test, ağaç başına |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step22_ideal_candidates.csv` | Her kol: aday mı, kısıtlar, kapsam GA, maliyet, seçim işaretleri |
| `step22_ideal_selection.json` | Seçilen yapılandırma, ölçüt, kısıtlar, birleşim kolları |
| `step22_before_after.csv` | Adım 20 sistemi ↔ ideal sistem (val, test) |
| `step22_offline_test_ideal.json` | İdeal sistemin test kümesindeki çevrimdışı raporu (benchmark.offline_eval; ağaç ve sınır bandı kırılımları) |
