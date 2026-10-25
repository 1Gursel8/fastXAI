<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yüksüz ve patlama koşumları**

| Koşul | İlk yanıt p50 / p99 (ms) | Sonucun gelmesi p50 / p99 (ms) | Kuyrukta bekleme p50 | TreeSHAP p50 (ms) |
|---|---|---|---|---|
| Yüksüz · 4 worker | 0,85 / 1,21 | 3,1 / 3,6 | 0,8 | 2,07 |
| Patlama · 4 worker | 0,91 / 1,31 | 3,4 / 4,1 | 0,9 | 2,24 |
| Yüksüz · 1 worker | 0,83 / 1,25 | 2,8 / 3,5 | 0,7 | 1,96 |
| Patlama · 1 worker (kuyruk ~490) | 0,77 / 0,99 | 747,9 / 1396,7 | 745,6 | 2,02 |

*Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
