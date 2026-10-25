<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yüksüz ve patlama koşumları**

| Koşul | İlk yanıt p50 / p99 (ms) | Sonucun gelmesi p50 / p99 (ms) | Kuyrukta bekleme p50 | TreeSHAP p50 (ms) |
|---|---|---|---|---|
| Yüksüz · 4 worker | 0,85 / 1,00 | 3,1 / 3,3 | 0,8 | 2,07 |
| Patlama · 4 worker | 0,94 / 1,42 | 3,4 / 4,1 | 0,9 | 2,25 |
| Yüksüz · 1 worker | 0,84 / 1,42 | 2,8 / 3,5 | 0,7 | 1,97 |
| Patlama · 1 worker (kuyruk ~490) | 0,77 / 1,86 | 1017,2 / 1848,1 | 1015,0 | 2,04 |

*Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_t015*
