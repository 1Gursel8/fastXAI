# Adım 23 / K30 — Yük taraması (gecikme–yük eğrileri, kırılma noktaları)

Sabit hızlı adımlar; her adım aynı mutlak hızla üç sisteme, aynı gövdelerle, sıra tekrar başına dönüşümlü. Adımlar arasında kuyruklar boşaltılır, sonuç kayıtları temizlenir, boşta kapısı beklenir.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_gecikme_yuk.png` | İlk yanıt p95 ve açıklamanın hazır olması p95, gönderim hızına göre |
| `F2_islem_hizi.png` | Hazır olan istek/sn ve işlenen pay |
| `F3_cpu.png` | İstek başına CPU ve ortalama çekirdek |
| `F4_s3_dogrulama.png` | S3: doğrulama gecikmesi ve bekleyen doğrulamalar |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kirilma` | Dayanılan en yüksek hız |
| `T2_adimlar` | Adım başına bütün ölçütler |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step23_sweep_levels.csv` | Sistem × tekrar × adım |
| `step23_sweep_breakpoints.csv` | Kırılma noktaları |
| `step23_sweep_seconds.csv.gz` | Saniyelik: gönderim, gecikme, kuyruklar, CPU |
