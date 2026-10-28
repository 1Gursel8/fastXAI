# Adım 23 — Uçtan uca yük ölçümleri (K30) ve doğrulamada sınıra-yakınlık önceliği

Kararlar: ILERLEME.md → K28, K30 (kullanıcı) ve mdDosyalari/verilenKararlarAdim23.md (D1–). Ham veri git dışında (`~/fastxai_raw.noindex/step23/`); buradaki her görsel yalnızca `data/` klasörlerinden `python -m benchmark.generate_reports step23` ile üretilir (veri: `benchmark.k30_summary`, öncelik: `benchmark.e2e_summary priority`).

İlk ölçümler (K28 profili, tek yük düzeyi, 2'şer saat) **eski sonuçlar** olarak [`../step23_eski_v1/`](../step23_eski_v1/README.md) klasöründe.

| Klasör | İçerik |
|---|---|
| `figures/`, `tables/`, `data/` | K30 kalibrasyonu ve planı, yük profilleri, bütün denemeler, takılma taraması |
| [`tarama/`](tarama/README.md) | Yük taraması: gecikme–yük eğrileri, kırılma noktaları, CPU |
| [`tepe_vadi/`](tepe_vadi/README.md) | S1'in kapasitesinin altında ve üstünde tepe (3 tekrar) |
| [`dayaniklilik/`](dayaniklilik/README.md) | Her sistem 2 saat: sızıntı ve döngüden döngüye kötüleşme |
| [`oncelik/`](oncelik/README.md) | Sınıra yakınların doğrulamada önceliği: açık ↔ kapalı (K27 #10, D1) |

Kök grafik ve tablolar:

| Dosya | Ne gösteriyor |
|---|---|
| `figures/F1_yuk_profilleri.png` | Tepe-vadi ve dayanıklılık profilleri, ölçülen kapasiteler |
| `tables/T1_kalibrasyon_plan` | Kalibrasyon (C1, C2, C3, istemci tavanı) ve plan |
| `tables/T2_protokol` | Bütün denemeler ve geçerlilik |
