<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**A — Rastgele çiftler (grup başına 5.000)**

| Grup | ρ(mesafe, kosinüs) | ρ(mesafe, RMSE) | Eşik içi çift | Aynı bölme | Aynı karar | Aynı bölme + karar: ρ(mesafe, kosinüs) |
|---|---|---|---|---|---|---|
| Tüm test | -0,085 | 0,066 | %0,32 | %12,5 | %55,8 | -0,231 (n=349) |
| Karar sınırına yakın | -0,084 | 0,061 | %0,44 | %11,6 | %49,6 | -0,187 (n=300) |
| Sınırdan uzak | -0,115 | 0,085 | %0,38 | %12,1 | %58,5 | -0,298 (n=366) |

*Test kümesi · d = 10 öznitelik · eşik 0,474 (t_norm 0,15 · √d) · model 5b67348379f3*
