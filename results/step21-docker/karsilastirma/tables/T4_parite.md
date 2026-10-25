<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Docker (Linux) ↔ macOS: belirlenimci sonuçlar aynı mı?**

| Karşılaştırma | Öğe | n | Farklı | En büyük fark |
|---|---|---|---|---|
| çevrimdışı test sonuçları, indeks adim20 | probability | 61.503 | 299 | 6,0e-08 |
| çevrimdışı test sonuçları, indeks adim20 | decision | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks adim20 | is_served | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks adim20 | centroid_id | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks adim20 | top1_match | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks t015 | probability | 61.503 | 299 | 6,0e-08 |
| çevrimdışı test sonuçları, indeks t015 | decision | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks t015 | is_served | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks t015 | centroid_id | 61.503 | 0 | — |
| çevrimdışı test sonuçları, indeks t015 | top1_match | 61.503 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | index/accept_tree.npz | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | index/index_meta.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | index/reject_tree.npz | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | model/decision_threshold.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | model/model_meta.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | model/xgb_model.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | preprocessor.json | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | scaler_bounds.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | selected_features.json | 1 | 1 | bayt farklı |
| boru hattı sıfırdan (Linux) ↔ host | splits/centroid_pool_ids.csv | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | splits/fit_ids.csv | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | splits/split_summary.json | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | splits/test_ids.csv | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | splits/val_ids.csv | 1 | 0 | — |
| boru hattı sıfırdan (Linux) ↔ host | reports/results_offline_test.csv | 1 | 1 | bayt farklı |

*Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
