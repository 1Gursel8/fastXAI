<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 20 sistemi ↔ ideal sistem: val (seçim) ve test (yalnızca nihai rapor)**

| Yapılandırma | Küme | Kapsam | Kritik tutarsızlık | Onay tutars. | Red tutars. | Onay kapsam | Red kapsam | Top-1 |
|---|---|---|---|---|---|---|---|---|
| Adım 20 (pay yok) | val | %57,9 | %24,9 | %25,0 | %24,9 | %50,3 | %73,3 | %75,1 |
| Adım 20 (pay yok) | test | %57,9 | %25,7 | %25,7 | %25,7 | %50,5 | %73,2 | %74,3 |
| İdeal (adım 22) | val | %82,4 | %24,1 | %24,1 | %24,0 | %78,2 | %91,0 | %75,9 |
| İdeal (adım 22) | test | %81,8 | %24,5 | %24,2 | %25,0 | %77,4 | %90,9 | %75,5 |

*val · kısıt: her ağaçta kritik tutarsızlığın Wilson %95 üst sınırı ≤ %25, tekil sorgu p99 ≤ 1 ms, bellek ≤ 500 MB · ölçüt: en çok kapsam; bootstrap GA içinde eşitlikte en az bellek, sonra en düşük p50 (K27 #1)*
