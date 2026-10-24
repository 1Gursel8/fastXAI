<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**K24 tekrarı: yeni indeksle motor seçimi — C++ (leaf 32) → C++ (leaf 32)**

| Motor | En iyi leaf_size (adım 19 → yeni) | val tekil p50 (µs) | val tekil p99 (µs) | p50 oranı (yeni / eski) |
|---|---|---|---|---|
| C++ | 32 → 32 | 6,4 → 9,1 | 31,5 → 38,5 | 1,43× |
| scipy (sözleşmeli) | 64 → 64 | 45,9 → 50,6 | 82,7 → 98,2 | 1,10× |
| Saf Python | 8 → 8 | 390,4 → 622,9 | 1.867 → 2.850 | 1,60× |

*centroid onay 37.308 → 86.169, red 16.787 → 34.664 · aynı ölçüm protokolü (adım 19) · ayrıntı: motor_tekrari/*
