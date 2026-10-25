<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Aynı veri, kod ve ayarlar: model eğitimi platformlar arasında aynı çıkıyor mu?**

|  | Host (macOS) boru hattı | Linux'ta sıfırdan |
|---|---|---|
| model_version | 5b67348379f3 | d386ed3c3219 |
| kullanılan öznitelik | 213 | 214 |
| AUC (val / test) | 0,7519 / 0,7569 | 0,7562 / 0,7562 |
| kapılar (val'de seçildi) | 0,74 / 0,85 | 0,76 / 0,86 |
| hit (test) | %90,3 | %93,4 |
| kapsam (test) | %57,9 | %63,0 |
| top-1 (sunulanlar) | %74,3 | %75,4 |
| kritik tutarsızlık | %25,7 | %24,6 |

*Bölmeler ve önişleme bayt düzeyinde aynı (T4); XGBoost modeli farklı. Linux hattı config'teki adım 20 eşikleriyle, kendi val kapı seçimiyle değerlendirildi · Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
