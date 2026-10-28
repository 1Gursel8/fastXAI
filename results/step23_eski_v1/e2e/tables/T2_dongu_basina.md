<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Döngü ve aşama başına (bozulma denetimi)**

| Sistem | Döngü | Aşama | İstek | İlk yanıt p99 ms | Hazır p99 ms | Kendi p95 sn | Acil TreeSHAP ms | Sunulan | Tutarsızlık | CPU ort. çekirdek | Bellek sonu MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S3 Fast-XAI | 1 | durgun once | 29.160 | 8,1 | 15,1 | 5,0 | 5,54 | %81,7 | %24,0 | 0,42 | 2625 |
| S3 Fast-XAI | 1 | durgun sonra | 29.160 | 8,0 | 14,9 | 126,2 | 5,18 | %81,7 | %24,0 | 0,42 | 2625 |
| S3 Fast-XAI | 1 | tepe | 81.090 | 16,2 | 15,7 | 189,7 | 2,49 | %81,7 | %24,0 | 0,42 | 2625 |
| S3 Fast-XAI | 2 | durgun once | 29.160 | 8,5 | 15,4 | 4,9 | 5,42 | %81,7 | %23,9 | 0,43 | 2597 |
| S3 Fast-XAI | 2 | durgun sonra | 29.160 | 8,0 | 14,9 | 125,6 | 5,19 | %81,7 | %23,9 | 0,43 | 2597 |
| S3 Fast-XAI | 2 | tepe | 81.090 | 40,1 | 36,7 | 189,7 | 2,51 | %81,7 | %23,9 | 0,43 | 2597 |
| S3 Fast-XAI | 3 | durgun once | 29.160 | 8,2 | 15,1 | 4,9 | 5,50 | %81,7 | %24,1 | 0,43 | 2597 |
| S3 Fast-XAI | 3 | durgun sonra | 29.160 | 8,2 | 15,2 | 125,6 | 5,19 | %81,7 | %24,1 | 0,43 | 2597 |
| S3 Fast-XAI | 3 | tepe | 81.090 | 23,8 | 22,7 | 189,7 | 2,50 | %81,7 | %23,9 | 0,43 | 2597 |
| S3 Fast-XAI | 4 | durgun once | 29.160 | 8,0 | 15,2 | 5,0 | 5,55 | %81,6 | %23,9 | 0,43 | 2614 |
| S3 Fast-XAI | 4 | durgun sonra | 29.160 | 8,3 | 15,3 | 126,4 | 5,43 | %81,6 | %23,9 | 0,43 | 2614 |
| S3 Fast-XAI | 4 | tepe | 81.090 | 21,8 | 21,1 | 189,6 | 2,50 | %81,7 | %24,0 | 0,43 | 2614 |
| S2 asenkron önbelleksiz | 1 | durgun once | 29.160 | 5,9 | 10,8 | 0,0 | 3,98 | %0,0 | — | 0,63 | 2002 |
| S2 asenkron önbelleksiz | 1 | durgun sonra | 29.160 | 5,6 | 10,3 | 0,0 | 3,94 | %0,0 | — | 0,63 | 2002 |
| S2 asenkron önbelleksiz | 1 | tepe | 81.090 | 478,9 | 12328,4 | 12,2 | 2,86 | %0,0 | — | 0,63 | 2002 |
| S2 asenkron önbelleksiz | 2 | durgun once | 29.160 | 5,1 | 9,8 | 0,0 | 3,98 | %0,0 | — | 0,61 | 1964 |
| S2 asenkron önbelleksiz | 2 | durgun sonra | 29.160 | 6,0 | 10,6 | 0,0 | 4,03 | %0,0 | — | 0,61 | 1964 |
| S2 asenkron önbelleksiz | 2 | tepe | 81.090 | 336,2 | 6657,8 | 6,6 | 2,63 | %0,0 | — | 0,61 | 1964 |
| S2 asenkron önbelleksiz | 3 | durgun once | 29.160 | 5,7 | 10,4 | 0,0 | 4,07 | %0,0 | — | 0,61 | 1979 |
| S2 asenkron önbelleksiz | 3 | durgun sonra | 29.160 | 5,6 | 10,3 | 0,0 | 4,06 | %0,0 | — | 0,61 | 1979 |
| S2 asenkron önbelleksiz | 3 | tepe | 81.090 | 224,7 | 8036,5 | 8,0 | 2,66 | %0,0 | — | 0,61 | 1979 |
| S2 asenkron önbelleksiz | 4 | durgun once | 29.160 | 5,6 | 10,1 | 0,0 | 4,09 | %0,0 | — | 0,61 | 2004 |
| S2 asenkron önbelleksiz | 4 | durgun sonra | 29.160 | 5,5 | 10,2 | 0,0 | 3,96 | %0,0 | — | 0,61 | 2004 |
| S2 asenkron önbelleksiz | 4 | tepe | 81.090 | 77,3 | 6463,8 | 6,4 | 2,63 | %0,0 | — | 0,61 | 2004 |
| S1 senkron saf TreeSHAP | 1 | durgun once | 29.160 | 11,0 | 11,0 | 0,0 | — | %0,0 | — | 0,42 | 1098 |
| S1 senkron saf TreeSHAP | 1 | durgun sonra | 29.160 | 10,7 | 10,7 | 0,0 | — | %0,0 | — | 0,42 | 1098 |
| S1 senkron saf TreeSHAP | 1 | tepe | 81.090 | 22,5 | 22,5 | 0,0 | — | %0,0 | — | 0,42 | 1098 |
| S1 senkron saf TreeSHAP | 2 | durgun once | 29.160 | 10,8 | 10,8 | 0,0 | — | %0,0 | — | 0,42 | 1188 |
| S1 senkron saf TreeSHAP | 2 | durgun sonra | 29.160 | 10,7 | 10,7 | 0,0 | — | %0,0 | — | 0,42 | 1188 |
| S1 senkron saf TreeSHAP | 2 | tepe | 81.090 | 40,5 | 40,5 | 0,0 | — | %0,0 | — | 0,42 | 1188 |
| S1 senkron saf TreeSHAP | 3 | durgun once | 29.160 | 10,7 | 10,7 | 0,0 | — | %0,0 | — | 0,42 | 1213 |
| S1 senkron saf TreeSHAP | 3 | durgun sonra | 29.160 | 10,6 | 10,6 | 0,0 | — | %0,0 | — | 0,42 | 1213 |
| S1 senkron saf TreeSHAP | 3 | tepe | 81.090 | 23,2 | 23,2 | 0,0 | — | %0,0 | — | 0,42 | 1213 |
| S1 senkron saf TreeSHAP | 4 | durgun once | 29.160 | 10,8 | 10,8 | 0,0 | — | %0,0 | — | 0,42 | 1226 |
| S1 senkron saf TreeSHAP | 4 | durgun sonra | 29.160 | 10,8 | 10,8 | 0,0 | — | %0,0 | — | 0,42 | 1226 |
| S1 senkron saf TreeSHAP | 4 | tepe | 81.090 | 33,0 | 33,0 | 0,0 | — | %0,0 | — | 0,42 | 1226 |
