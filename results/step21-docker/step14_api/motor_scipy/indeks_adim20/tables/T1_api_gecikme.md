<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 14 ölçümü Docker'da: tek istek gecikmesi (1000 istek, yük yok)**

| Düzey | Ön açıklama p50 (ms) | TreeSHAP yolu / önbelleksiz (ms) | Hızlanma |
|---|---|---|---|
| Servis (HTTP yok) | 0,332 | 2,245 | 6,76× |
| HTTP (TestClient) | 1,561 | 3,527 | 2,26× |
| Karışık iş yükü, ortalama (ms) | 1,201 | 2,265 | 1,89× |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
