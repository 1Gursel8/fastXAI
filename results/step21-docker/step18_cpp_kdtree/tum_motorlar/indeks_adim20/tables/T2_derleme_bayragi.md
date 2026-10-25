<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Derleme bayrağının parite üzerindeki etkisi (test sorguları, oracle'a göre)**

| Derleme | Ağaç | Sorgu | İndeks farkı | Mesafe farkı | Hit/miss farkı | En büyük mesafe farkı |
|---|---|---|---|---|---|---|
| -ffp-contract=off (sistem) | Onay ağacı | 41.313 | 0 | 0 | 0 | 0 |
| bayrak yok (derleyici varsayılanı) | Onay ağacı | 41.313 | 0 | 21 | 0 | 6,9e-18 |
| -ffp-contract=fast | Onay ağacı | 41.313 | 0 | 21 | 0 | 6,9e-18 |
| -ffp-contract=off (sistem) | Red ağacı | 20.190 | 0 | 0 | 0 | 0 |
| bayrak yok (derleyici varsayılanı) | Red ağacı | 20.190 | 0 | 14 | 0 | 1,4e-17 |
| -ffp-contract=fast | Red ağacı | 20.190 | 0 | 14 | 0 | 1,4e-17 |

*d = 10 · centroid: onay 86.169, red 34.664 · leaf_size 32 · ε = 0 · gcc 12.2.0, -O3 -ffp-contract=off -fno-fast-math · scipy 1.17.1 · Apple M1, 8 GB · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: tum_motorlar/indeks_adim20*
