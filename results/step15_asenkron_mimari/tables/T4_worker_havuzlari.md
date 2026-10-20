<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Worker havuzu karşılaştırması**

| Havuz | Tamamlanan | Hata | Görev/sn |
|---|---|---|---|
| prefork, 4 alt süreç | 0/50 | 50 | — |
| threads, 4 iş parçacığı, prefetch 1 | 113/400 | 0 | 2,5 |
| threads, 4 iş parçacığı, prefetch 4 | 400/400 | 0 | 155,3 |
| solo, 1 süreç | 1000/1000 | 0 | 297,5 |
| solo, 4 ayrı süreç (seçilen) | 4000/4000 | 0 | 861,7 |

*Zaman aşımı 45 sn · Apple M1, 8 GB*
