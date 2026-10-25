<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yeni geçerlilik ölçütleri geriye dönük: 60 koşumdan 4'i geçersiz**

| Kaynak (kol) | Koşum | Koşul | İstemci gecikmesi (ms) | TreeSHAP kayması | Geçerli |
|---|---|---|---|---|---|
| motor_scipy/indeks_adim20 (ilk ölçüm) | 1 | geri_basinc_acik | 20,6 | %2,4 | HAYIR |
| motor_scipy/indeks_t015 (ilk ölçüm) | 1 | geri_basinc_acik | 90,6 | %9,0 | HAYIR |
| motor_scipy/indeks_t015 (ilk ölçüm) | 3 | geri_basinc_kapali | 60,4 | %2,0 | HAYIR |
| profil_tepe_660/motor_scipy/indeks_t015 (ilk ölçüm) | 1 | geri_basinc_acik | 78,4 | %4,3 | HAYIR |

*Ölçütler: tepe döneminde istemci gecikmesi ≤ 10 ms, tepe TreeSHAP ilk koşuma göre ≤ %5 yavaş. İşaretlenenlerin hepsi scipy kollarının İLK ölçümünde (ilk_olcum/); yeniden koşulup geçerli bulundular. Yerel ölçüm ve C++ kolları temiz · Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
