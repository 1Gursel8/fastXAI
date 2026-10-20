# Adım 9 — Temel hipotez testi: rapor çıktıları

Üretim: `python -m benchmark.hypothesis_test` (ölçüm + ham veri) ve `python -m benchmark.generate_reports step09`. Ayrıntılı anlatım: [step9_results.md](../../mdDosyalari/step9_results.md). Yeniden çalıştırmada A/B/C/D sonuçları eski raporla birebir aynı çıktı (sabit tohumlar).

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_rastgele_ciftler.png` | Spec §7.2: rastgele çiftlerde mesafe ↔ kosinüs yoğunluğu, üç grup | Yöntem / hipotez (zayıf global ilişki) |
| `F2_mesafe_benzerlik_katmanli.png` | D ve B: mesafe aralığına göre kosinüs ve top-1 | Ana bulgu: yakınlık benzerliği öngörüyor |
| `F3_yerel_en_yakin_komsu.png` | B: komşu mesafesi dağılımı ve eşik içi doğruluk | Önbelleğin çalıştığı bölge |
| `F4_top1_teshis.png` | C: sütun kapsamı ve yakın-eşitlik | Teşhis |
| `F5_top1_neden_dagilimi.png` | Gerçek ana nedenlerin dağılımı, KD-Tree'de olup olmadıkları | Teşhis / AMT_CREDIT |
| `F6_marj_kapisi_egrisi.png` | Marj kapısı eğrisi (K12'nin kaynağı) | Önerilen mekanizma |
| `F7_alt_gruplar.png` | Sınıra yakın/uzak, onay/red | Spec'in güvenlik mekanizması tartışması |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_A_rastgele_ciftler` | A: korelasyonlar ve çiftlerin bölme/karar payları |
| `T2_B_yerel_komsu` | B: genel sonuçlar ve alt gruplar |
| `T3_D_katmanli_ciftler` | D: mesafe aralıklarına göre |
| `T4_C_teshis` | C: teşhis |
| `T5_karar_noktasi` | Karar noktası ve kararlar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step09_random_pairs.csv.gz` | A: her rastgele çift (grup, mesafe, kosinüs) |
| `step09_local_nn.csv` | B: her sorgu (mesafe/eşik, kosinüs, top-1, sınır bandı) |
| `step09_hypothesis_report.json` | Bütün özetler ve koşullar |
