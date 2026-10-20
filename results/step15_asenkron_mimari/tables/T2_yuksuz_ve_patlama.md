<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Yüksüz ve patlama koşumları**

| Koşul | İlk yanıt p50 / p99 (ms) | Sonucun gelmesi
p50 / p99 (ms) | Kuyrukta
bekleme p50 | TreeSHAP
p50 (ms) |
|---|---|---|---|---|
| Yüksüz · 4 worker | 1,53 / 3,00 | 3,8 / 5,3 | 1,2 | 2,11 |
| Patlama · 4 worker | 1,47 / 2,65 | 3,9 / 5,1 | 1,1 | 2,24 |
| Yüksüz · 1 worker | 1,43 / 2,18 | 3,5 / 4,3 | 1,0 | 2,05 |
| Patlama · 1 worker (kuyruk ~490) | 1,24 / 2,22 | 913,4 / 1634,2 | 910,9 | 2,10 |

*Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB*
