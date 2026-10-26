<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Toplu TreeSHAP: örnek başına süre**

| Toplu boyut | µs/örnek (medyan) | en az | en çok | Tekile göre hız |
|---|---|---|---|---|
| 1 | 1950,0 | 1937,0 | 1981,1 | 1,00× |
| 10 | 1470,4 | 1469,1 | 1515,5 | 1,33× |
| 50 | 1427,8 | 1426,5 | 1452,5 | 1,37× |
| 100 | 1425,8 | 1422,6 | 1439,0 | 1,37× |
| 250 | 1419,4 | 1417,7 | 1424,6 | 1,37× |
| 500 | 1419,7 | 1419,6 | 1425,2 | 1,37× |
| 1.000 | 1417,9 | 1417,1 | 1439,1 | 1,38× |
| 2.000 | 1421,3 | 1417,7 | 1456,7 | 1,37× |
| 5.000 | 1419,4 | 1418,9 | 1420,9 | 1,37× |

*TreeSHAP (xgboost pred_contribs), nthread = 1 (worker düzeni), test başvuruları, 5 tekrar · Apple M1, 8 GB*
