<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yüksüz ve patlama koşumları**

| Koşul | İlk yanıt p50 / p99 (ms) | Sonucun gelmesi p50 / p99 (ms) | Kuyrukta bekleme p50 | TreeSHAP p50 (ms) |
|---|---|---|---|---|
| Yüksüz · 4 worker | 0,97 / 1,56 | 3,1 / 4,0 | 0,8 | 2,12 |
| Patlama · 4 worker | 1,04 / 1,40 | 3,4 / 4,0 | 0,9 | 2,27 |
| Yüksüz · 1 worker | 0,94 / 1,13 | 2,8 / 3,2 | 0,7 | 1,98 |
| Patlama · 1 worker (kuyruk ~490) | 0,89 / 1,97 | 891,5 / 1743,1 | 889,2 | 2,05 |

*Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_t015*
