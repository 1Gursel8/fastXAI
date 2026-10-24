<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Aşırı yük senaryosu (ilk ölçüm; son tarih 15 sn)**

| Koşul | Acil, tepe p50 | En büyük acil kuyruk | Doğrulama gecikmesi p50 / en büyük (sn) | Son tarih içinde | Son tarihte koşulsuz | Doğrulanan / sunulan | İstemci gecikmesi ort. (ms) | Dış CPU (%) |
|---|---|---|---|---|---|---|---|---|
| Doğrulama kapalı | 5,04 sn | 3.128 | — | — | — | — | 4 | 17,6 |
| Geri basınç açık (sistem) | 6,45 sn | 4.867 | 16,0 / 16,9 | %15,5 | %80,6 | 30.042 / 30.042 | 475 | 28,0 |
| Geri basınç kapalı | 9,36 sn | 5.249 | 1,0 / 2,0 | %100,0 | %0,0 | 30.042 / 30.042 | 1.275 | 35,8 |

*Yalnızca son tarih güvencesinin kanıtı. Koşullar arası fark yorumlanmaz: dış arka plan yükü koşumlar arasında %10–43, istemci bazı koşumlarda takvimin ~1 sn gerisinde.*
