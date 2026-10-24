<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**dynamic_threshold: true yolu (kurulum içinden) ölçümle aynı sonucu veriyor mu?**

| Ağaç | Ölçüm: golden T | dynamic_threshold: T | Kapı (ölçüm / dinamik) | val kapsamı (ölçüm / dinamik) | Bit düzeyinde aynı |
|---|---|---|---|---|---|
| Onay ağacı | 0,0793 | 0,0793 | 0,74 / 0,74 | %50,24 / %50,24 | evet |
| Red ağacı | 0,0923 | 0,0923 | 0,85 / 0,85 | %73,33 / %73,33 | evet |

*index_builder.build → golden-section (C++) → seçim config'e bellekte → router; indeks diske yazılmadı · benchmark.threshold_search dynamic_check*
