<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Test paketi Docker'da (Linux)**

| Koşum | Toplam | Geçen | Başarısız | Atlanan | Süre (sn) |
|---|---|---|---|---|---|
| C++ açık | 235 | 224 | 0 | 11 | 36,5 |
| FASTXAI_USE_CPP=0 | 218 | 196 | 0 | 22 | 30,5 |

*Atlananlar: yerel results/ verisini ya da git'i gerektiren rapor testleri ve C++ kapalıyken C++ testleri (liste: data/step21_pytest.csv) · Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
