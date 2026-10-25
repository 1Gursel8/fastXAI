<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Konteyner bellekleri (docker stats)**

| Konteyner | Bellek |
|---|---|
| code-beat-1 | 46.9MiB |
| code-worker-verify-1 | 162.5MiB |
| code-worker-urgent-3 | 157.8MiB |
| code-worker-urgent-1 | 157.6MiB |
| code-api-1 | 283MiB |
| code-worker-urgent-4 | 156.3MiB |
| code-worker-dispatch-1 | 54MiB |
| code-worker-urgent-2 | 156MiB |
| code-redis-cache-1 | 10.7MiB |
| code-redis-broker-1 | 23.23MiB |

*Compose: 2 Redis + API + 4 acil + 1 doğrulama + sevkiyat + Beat, istemci ayrı konteynerde, HTTP (Compose ağı) · adım 20 indeksi, C++ · VM dışı host CPU ort. %12,3*
