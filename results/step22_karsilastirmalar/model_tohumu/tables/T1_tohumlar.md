<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Model tohumu oynaklığı (ideal yapılandırma ayarlarıyla)**

| Model | Sürüm | Test AUC | Karar eşiği | d | T onay / red | g onay / red | val kapsam | val tutars. | test kapsam | test tutars. | test onay tutars. | test red tutars. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sistem (tohum 42) | 5b67348379f3 | 0,7569 | 0,0781 | 6 | 0,0876 / 0,1000 | 0,87 / 0,94 | %82,4 | %24,1 | %81,8 | %24,5 | %24,2 | %25,0 |
| tohum 43 | 80de08c64a83 | 0,7549 | 0,0792 | 6 | 0,0957 / 0,1000 | 0,88 / 0,94 | %83,7 | %24,1 | %83,5 | %23,9 | %23,8 | %23,9 |
| tohum 44 | 3e20ee88ec78 | 0,7556 | 0,0730 | 6 | 0,0929 / 0,1400 | 0,87 / 0,94 | %82,7 | %24,0 | %82,3 | %24,4 | %24,0 | %25,0 |
| tohum 45 | 370c7e5aaa6c | 0,7563 | 0,0717 | 6 | 0,1200 / 0,1260 | 0,87 / 0,93 | %82,7 | %24,0 | %82,1 | %24,2 | %23,8 | %24,7 |

*her tohumda bütün hat yeniden (model, Youden eşiği, öznitelik sıralaması, eşik araması, kapı; val) · test yalnızca rapor · Apple M1, 8 GB*
