<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Derleme bayrağının parite üzerindeki etkisi (test sorguları, oracle'a göre)**

| Derleme | Ağaç | Sorgu | İndeks farkı | Mesafe farkı | Hit/miss farkı | En büyük mesafe farkı |
|---|---|---|---|---|---|---|
| -ffp-contract=off (sistem) | Onay ağacı | 41.313 | 0 | 0 | 0 | 0 |
| bayrak yok (derleyici varsayılanı) | Onay ağacı | 41.313 | 0 | 33 | 0 | 2,8e-17 |
| -ffp-contract=fast | Onay ağacı | 41.313 | 0 | 33 | 0 | 2,8e-17 |
| -ffp-contract=off (sistem) | Red ağacı | 20.190 | 0 | 0 | 0 | 0 |
| bayrak yok (derleyici varsayılanı) | Red ağacı | 20.190 | 0 | 15 | 0 | 1,4e-17 |
| -ffp-contract=fast | Red ağacı | 20.190 | 0 | 15 | 0 | 1,4e-17 |

*d = 10 · centroid: onay 37.308, red 16.787 · leaf_size 32 · ε = 0 · clang 16.0.0 (clang-1600.0.26.6), -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB*
