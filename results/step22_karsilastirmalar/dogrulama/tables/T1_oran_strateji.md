<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Doğrulama oranı × strateji (val, ideal)**

| Oran | Strateji | Puan | Doğrulanan | CPU | Yakalanan | Düzeltilmeyen | Düzeltilmeyen (isteklerin) | Tahmin | GA gerçeği kapsıyor |
|---|---|---|---|---|---|---|---|---|---|
| 1,00 | hybrid | boundary | 22.804 | %100,0 | 5.489 | 0 | %0,00 | %24,4 | evet |
| 1,00 | hybrid | combined | 22.804 | %100,0 | 5.489 | 0 | %0,00 | %24,4 | evet |
| 1,00 | hybrid | margin_to_gate | 22.804 | %100,0 | 5.489 | 0 | %0,00 | %24,4 | evet |
| 1,00 | priority | boundary | 22.804 | %100,0 | 5.489 | 0 | %0,00 | — | — |
| 1,00 | priority | combined | 22.804 | %100,0 | 5.489 | 0 | %0,00 | — | — |
| 1,00 | priority | margin_to_gate | 22.804 | %100,0 | 5.489 | 0 | %0,00 | — | — |
| 1,00 | random | - | 22.804 | %99,5 | 5.489 | 0 | %0,00 | %24,1 | evet |
| 0,50 | hybrid | boundary | 11.402 | %50,0 | 3.138 | 2.351 | %8,49 | %24,0 | evet |
| 0,50 | hybrid | combined | 11.402 | %50,0 | 3.654 | 1.835 | %6,63 | %24,0 | evet |
| 0,50 | hybrid | margin_to_gate | 11.402 | %50,0 | 3.769 | 1.720 | %6,21 | %24,0 | evet |
| 0,50 | priority | boundary | 11.402 | %50,0 | 3.252 | 2.237 | %8,08 | — | — |
| 0,50 | priority | combined | 11.402 | %50,0 | 4.078 | 1.411 | %5,10 | — | — |
| 0,50 | priority | margin_to_gate | 11.402 | %50,0 | 4.313 | 1.176 | %4,25 | — | — |
| 0,50 | random | - | 11.443 | %49,9 | 2.791 | 2.698 | %9,75 | %24,4 | evet |
| 0,25 | hybrid | boundary | 5.701 | %25,0 | 1.600 | 3.889 | %14,05 | %23,8 | evet |
| 0,25 | hybrid | combined | 5.701 | %25,0 | 2.042 | 3.447 | %12,45 | %23,8 | evet |
| 0,25 | hybrid | margin_to_gate | 5.701 | %25,0 | 2.053 | 3.436 | %12,42 | %23,8 | evet |
| 0,25 | priority | boundary | 5.701 | %25,0 | 1.815 | 3.674 | %13,28 | — | — |
| 0,25 | priority | combined | 5.701 | %25,0 | 2.453 | 3.036 | %10,97 | — | — |
| 0,25 | priority | margin_to_gate | 5.701 | %25,0 | 2.548 | 2.941 | %10,63 | — | — |
| 0,25 | random | - | 5.745 | %25,1 | 1.380 | 4.109 | %14,85 | %24,0 | evet |
| 0,10 | hybrid | boundary | 2.280 | %10,0 | 640 | 4.849 | %17,52 | %24,6 | evet |
| 0,10 | hybrid | combined | 2.280 | %10,0 | 877 | 4.612 | %16,66 | %24,6 | evet |
| 0,10 | hybrid | margin_to_gate | 2.280 | %10,0 | 864 | 4.625 | %16,71 | %24,6 | evet |
| 0,10 | priority | boundary | 2.280 | %10,0 | 746 | 4.743 | %17,14 | — | — |
| 0,10 | priority | combined | 2.280 | %10,0 | 1.152 | 4.337 | %15,67 | — | — |
| 0,10 | priority | margin_to_gate | 2.280 | %10,0 | 1.123 | 4.366 | %15,78 | — | — |
| 0,10 | random | - | 2.287 | %10,0 | 556 | 4.933 | %17,82 | %24,3 | evet |
| 0,00 | hybrid | boundary | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | hybrid | combined | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | hybrid | margin_to_gate | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | priority | boundary | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | priority | combined | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | priority | margin_to_gate | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |
| 0,00 | random | - | 0 | %0,0 | 0 | 5.489 | %19,83 | — | — |

*val, ideal yapılandırma (combo_d6+pool_both+scale0.25) · sunulan 22.804 ön açıklama, gerçek kritik tutarsızlık %24,1 · TreeSHAP gerçekten hesaplandı (nthread 1, 500'lük toplu) · Apple M1, 8 GB*
