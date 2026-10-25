<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Worker havuzu karşılaştırması**

| Havuz | Tamamlanan | Hata | Görev/sn |
|---|---|---|---|
| prefork, 4 alt süreç | 50/50 | 0 | 227,8 |
| threads, 4 iş parçacığı, prefetch 1 | 112/400 | 0 | 2,5 |
| threads, 4 iş parçacığı, prefetch 4 | 400/400 | 0 | 157,9 |
| solo, 1 süreç | 1000/1000 | 0 | 328,6 |
| solo, 4 ayrı süreç (seçilen) | 4000/4000 | 0 | 996,3 |

*Zaman aşımı 45 sn · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: motor_cpp_custom/indeks_adim20*
