<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**B — Yerel en yakın komşu (5.000 test sorgusu)**

| Ölçüm | Değer |
|---|---|
| Eşik içinde komşusu olan sorgu | %99,7 |
| Eşik içinde top-1 / top-3 | %62,8 / %63,0 |
| Eşik içinde kosinüs / Kendall τ / RMSE | 0,721 / 0,752 / 0,038 |
| ρ(komşu mesafesi, kosinüs) / ρ(komşu mesafesi, top-1) | -0,122 / -0,093 |
| Eşik içinde: Sınıra yakın | %61,9 (n=480) |
| Eşik içinde: Sınırdan uzak | %62,9 (n=4.506) |
| Eşik içinde: Onay ağacı | %61,0 (n=3.358) |
| Eşik içinde: Red ağacı | %66,6 (n=1.628) |

*Test kümesi · d = 10 öznitelik · eşik 0,474 (t_norm 0,15 · √d) · model 5b67348379f3*
