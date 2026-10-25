<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 14 ölçümü Docker'da: tek istek gecikmesi (1000 istek, yük yok)**

| Düzey | Ön açıklama p50 (ms) | TreeSHAP yolu / önbelleksiz (ms) | Hızlanma |
|---|---|---|---|
| Servis (HTTP yok) | 0,251 | 2,158 | 8,60× |
| HTTP (TestClient) | 1,751 | 3,692 | 2,11× |
| Karışık iş yükü, ortalama (ms) | 1,078 | 2,131 | 1,98× |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
