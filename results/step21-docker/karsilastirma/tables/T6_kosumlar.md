<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Docker işleri ve ölçüm protokolü (50 iş; geçersiz deneme toplamı 1)**

| İş | Kol | Deneme | Geçerli | Süre (dk) | VM dışı host CPU ort. (%) |
|---|---|---|---|---|---|
| api_examples | motor_cpp_custom/indeks_adim20 | 1 | evet | 0,3 | 2,3 |
| api_examples | motor_cpp_custom/indeks_t015 | 1 | evet | 0,3 | 9,9 |
| api_examples | motor_scipy/indeks_adim20 | 1 | evet | 0,4 | 8,8 |
| api_examples | motor_scipy/indeks_t015 | 1 | evet | 0,4 | 14,2 |
| api_latency | motor_cpp_custom/indeks_adim20 | 1 | evet | 0,2 | 13,5 |
| api_latency | motor_cpp_custom/indeks_t015 | 1 | evet | 0,2 | 11,9 |
| api_latency | motor_scipy/indeks_adim20 | 1 | evet | 0,2 | 11,1 |
| api_latency | motor_scipy/indeks_t015 | 1 | evet | 0,2 | 11,4 |
| async_check_1w | motor_cpp_custom/indeks_adim20 | 1 | evet | 0,5 | 10,9 |
| async_check_1w | motor_cpp_custom/indeks_t015 | 1 | evet | 0,5 | 12,7 |
| async_check_1w | motor_scipy/indeks_adim20 | 1 | evet | 0,5 | 9,6 |
| async_check_1w | motor_scipy/indeks_t015 | 1 | evet | 0,5 | 10,3 |
| async_check_4w | motor_cpp_custom/indeks_adim20 | 1 | evet | 1,3 | 9,3 |
| async_check_4w | motor_cpp_custom/indeks_t015 | 1 | evet | 1,3 | 2,5 |
| async_check_4w | motor_scipy/indeks_adim20 | 1 | evet | 1,3 | 10,9 |
| async_check_4w | motor_scipy/indeks_t015 | 1 | evet | 1,3 | 10,3 |
| async_check_4w_cpus | cpu_sinirli_4/motor_cpp_custom/indeks_adim20 | 1 | evet | 1,3 | 5,7 |
| cpp_check | tum_motorlar/indeks_adim20 | 1 | evet | 9,2 | 8,7 |
| cpp_check | tum_motorlar/indeks_t015 | 1 | evet | 6,1 | 8,1 |
| dispatch_check | motor_cpp_custom/indeks_adim20 | 1 | evet | 21,7 | 3,3 |
| dispatch_check | motor_cpp_custom/indeks_t015 | 1 | evet | 21,6 | 4,4 |
| dispatch_check | motor_scipy/indeks_adim20 | 1 | evet | 21,7 | 6,8 |
| dispatch_check | motor_scipy/indeks_t015 | 1 | evet | 21,6 | 4,7 |
| dispatch_check_calibrated | profil_tepe_660/motor_cpp_custom/indeks_t015 | 1 | evet | 21,6 | 3,5 |
| dispatch_check_calibrated | profil_tepe_660/motor_scipy/indeks_t015 | 1 | evet | 21,7 | 3,1 |
| engine_compare | tum_motorlar/indeks_adim20 | 1 | evet | 6,1 | 2,0 |
| engine_compare | tum_motorlar/indeks_t015 | 1 | evet | 5,1 | 3,4 |
| latency_breakdown | motor_cpp_custom/indeks_adim20 | 2 | evet | 1,4 | 1,6 |
| latency_breakdown | motor_cpp_custom/indeks_t015 | 1 | evet | 1,4 | 11,0 |
| latency_breakdown | motor_scipy/indeks_adim20 | 1 | evet | 1,4 | 6,1 |
| latency_breakdown | motor_scipy/indeks_t015 | 1 | evet | 1,4 | 7,3 |
| offline_eval | tum_motorlar/indeks_adim20 | 1 | evet | 0,6 | 10,5 |
| offline_eval | tum_motorlar/indeks_t015 | 1 | evet | 0,6 | 6,7 |
| pipeline_determinism | tek_kol | 1 | evet | 3,0 | 2,5 |
| pytest | tek_kol | 1 | evet | 1,2 | 7,2 |
| threshold_search | motor_cpp_custom/indeksi_kendisi_kurar | 1 | evet | 29,4 | 3,2 |
| threshold_search | motor_scipy/indeksi_kendisi_kurar | 1 | evet | 28,7 | 1,9 |
| verification_check | motor_cpp_custom/indeks_adim20 | 1 | evet | 1,6 | 4,8 |
| verification_check | motor_cpp_custom/indeks_t015 | 1 | evet | 1,5 | 16,1 |
| verification_check | motor_scipy/indeks_adim20 | 1 | evet | 1,6 | 7,9 |
| verification_check | motor_scipy/indeks_t015 | 1 | evet | 1,6 | 14,3 |
| verification_cost | motor_cpp_custom/indeks_adim20 | 1 | evet | 0,7 | 12,1 |
| verification_cost | motor_cpp_custom/indeks_t015 | 1 | evet | 0,6 | 15,2 |
| verification_cost | motor_scipy/indeks_adim20 | 1 | evet | 0,7 | 12,6 |
| verification_cost | motor_scipy/indeks_t015 | 1 | evet | 0,7 | 9,4 |
| warm_up | motor_cpp_custom/indeks_adim20 | 1 | evet | 0,4 | 10,8 |
| warm_up | motor_cpp_custom/indeks_t015 | 1 | evet | 0,4 | 11,9 |
| warm_up | motor_scipy/indeks_adim20 | 1 | evet | 0,4 | 1,8 |
| warm_up | motor_scipy/indeks_t015 | 1 | evet | 0,3 | 2,7 |
| worker_pool_check | tek_kol | 1 | evet | 1,4 | 11,0 |

*Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, Apple M1, 8 GB, clang 16 · 50 iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)*
