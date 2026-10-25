<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Kilit deneyi: 4 eşzamanlı sevkiyatçı, 2.000 kayıt**

| Sevkiyat | Deneme | Çift işlenen deneme | Ort. çift kayıt | En çok çift kayıt | Her kayıt sevk edildi | Tam bir kez |
|---|---|---|---|---|---|---|
| Kilitsiz (aynı mantık) | 20 | 20 | 6.000 | 6.000 | evet | hayır |
| Kilitli (sistem) | 20 | 0 | 0 | 0 | evet | evet |

*Gerçek Celery gönderimi, dinlenmeyen bir kuyruğa; kayıt kaybı yok, kilitsizde aynı kayıt birden çok kez gidiyor · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
