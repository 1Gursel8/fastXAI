<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**CPU sınırının etkisi (4 worker, C++, adım 20 indeksi; tek istemci)**

| Docker CPU | Yüksüz ön açıklama p50 (ms) | Yüksüz bekleyen p50 (ms) | Patlama gönderim (istek/sn) | En derin kuyruk | Tamamlanma p50 (ms) | Tamamlanma p99 (ms) |
|---|---|---|---|---|---|---|
| sınırsız (VM'nin 8 CPU'su) | 0,478 | 0,847 | 1.367 | 0 | 3,36 | 4,08 |
| cpus = 4 | 0,503 | 0,854 | 1.359 | 0 | 3,37 | 4,04 |

*Tek istemcili ölçüm 4 çekirdeği zaten doldurmuyor → fark yok; etkisi eşzamanlı yükte ölçülmeli (adım 22) · Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
