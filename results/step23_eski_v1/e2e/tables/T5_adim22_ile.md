<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kısa tepe ölçümü (adım 22) ↔ uzun koşum (adım 23)**

| Sistem | Adım 22 tepe (739/sn × 15 sn) hazır p95 ms | Adım 23 tepeler hazır p95 ms | Adım 22 tepe CPU çekirdek | Adım 23 tepe CPU çekirdek |
|---|---|---|---|---|
| S3 Fast-XAI (API 4 süreç) | 4,7 | 6,4 | 2,65 | 2,27 |
| S2 asenkron önbelleksiz (API 4 süreç) | 45,5 | 10616,2 | 4,89 | 5,12 |

*Spec §7.3: ablation ve uçtan uca sonuçlar yan yana, biri diğerinin yerine geçmez. Tepe biçimleri farklı (adım 22: 15 sn basamak; adım 23: 3 dk yumuşak tepe, 865/sn).*
