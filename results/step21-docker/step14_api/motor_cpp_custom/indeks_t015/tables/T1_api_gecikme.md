<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 14 ölçümü Docker'da: tek istek gecikmesi (1000 istek, yük yok)**

| Düzey | Ön açıklama p50 (ms) | TreeSHAP yolu / önbelleksiz (ms) | Hızlanma |
|---|---|---|---|
| Servis (HTTP yok) | 0,250 | 2,156 | 8,62× |
| HTTP (TestClient) | 1,754 | 3,688 | 2,10× |
| Karışık iş yükü, ortalama (ms) | 1,265 | 2,151 | 1,70× |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
