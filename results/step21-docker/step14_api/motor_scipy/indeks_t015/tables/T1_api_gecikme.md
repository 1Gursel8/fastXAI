<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 14 ölçümü Docker'da: tek istek gecikmesi (1000 istek, yük yok)**

| Düzey | Ön açıklama p50 (ms) | TreeSHAP yolu / önbelleksiz (ms) | Hızlanma |
|---|---|---|---|
| Servis (HTTP yok) | 0,320 | 2,248 | 7,02× |
| HTTP (TestClient) | 1,863 | 3,841 | 2,06× |
| Karışık iş yükü, ortalama (ms) | 1,378 | 2,254 | 1,64× |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
