<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Seçilen ideal Fast-XAI yapılandırması**

| Ayar | Değer |
|---|---|
| Kol | combo_d6+pool_both+scale0.25 — d = 6 + Havuz: iki ağaç + Kümeleme ölçeği 0,25 |
| d / öznitelikler | 6: EXT_SOURCE_3, EXT_SOURCE_2, EXT_SOURCE_1, DAYS_EMPLOYED, DAYS_BIRTH, AMT_GOODS_PRICE |
| Kümeleme ölçeği | 0,25 |
| Havuz | both |
| Sınıra-yakınlık kapısı | kapalı |
| Eşik T (onay / red) | 0,0876 / 0,1000 |
| Kapı g (onay / red) | 0,87 / 0,94 |
| Kapı kuralı | Wilson %95 üst sınır ≤ %25 |
| Motor / ε / leaf_size | cpp_custom / 0 / config |
| Doğrulama oranı | 1,0 (K27 #4) |
| val kapsam / tutarsızlık | %82,4 / %24,1 |
| İndeks belleği | 161,0 MB |

*val · kısıt: her ağaçta kritik tutarsızlığın Wilson %95 üst sınırı ≤ %25, tekil sorgu p99 ≤ 1 ms, bellek ≤ 500 MB · ölçüt: en çok kapsam; bootstrap GA içinde eşitlikte en az bellek, sonra en düşük p50 (K27 #1)*
