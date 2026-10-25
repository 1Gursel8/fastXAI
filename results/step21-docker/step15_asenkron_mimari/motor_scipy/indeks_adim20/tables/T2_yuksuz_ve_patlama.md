<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yüksüz ve patlama koşumları**

| Koşul | İlk yanıt p50 / p99 (ms) | Sonucun gelmesi p50 / p99 (ms) | Kuyrukta bekleme p50 | TreeSHAP p50 (ms) |
|---|---|---|---|---|
| Yüksüz · 4 worker | 0,95 / 1,72 | 3,2 / 4,8 | 0,9 | 2,11 |
| Patlama · 4 worker | 1,01 / 1,37 | 3,4 / 3,9 | 0,9 | 2,25 |
| Yüksüz · 1 worker | 0,92 / 1,11 | 2,9 / 3,1 | 0,7 | 1,98 |
| Patlama · 1 worker (kuyruk ~490) | 0,88 / 1,10 | 659,5 / 1207,8 | 657,3 | 2,04 |

*Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_scipy/indeks_adim20*
