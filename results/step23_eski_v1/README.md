# Adım 23 — Uçtan uca uzun koşum ve doğrulamada sınıra-yakınlık önceliği

> **ESKİ SONUÇLAR (arşiv, 2026-10-27).** Bu klasör, adım 23'ün K28 profiliyle yapılan ilk ölçümleridir. Kullanıcı
> kararıyla (ILERLEME → K30) yük ölçümleri yeni kurallarla baştan yapıldı: mutlak hızlarla yük taraması, tepe-vadi ve
> dayanıklılık (`results/step23_uctan_uca/`). Bu sonuçlar silinmedi, karşılaştırma için duruyor. Neden yenilendi:
> K28 profili tek bir yük düzeyindeydi (S1'in kapasitesinin altında kaldığı için S3'ün farkı görünmedi); S2'nin ilk
> koşumunda bir takılma oldu (D13). Öncelik ölçümü (`oncelik/`) geçerliliğini koruyor ve yeni klasöre kopyalandı.
>
> - `e2e/` özetinde S2 için **ikinci koşum (rep1_a0, takılmasız)** kullanılır: özet kodu sistem başına son geçerli
>   koşumu alır. İlk koşum (rep0_a0, 3. döngüde takılma: 999 hata, en uzun istek 68,6 sn) `data/step23_stall_scan.csv`
>   tablosunda; S2 rep1'de 1 sn'yi aşan pencere 0, hata 0, en uzun istek 1,6 sn → takılma tekrarlanmadı.
> - Ham veri artık `~/fastxai_raw.noindex/step23_eski_v1/` (iCloud ve Spotlight dışı; D11).
> - Görseller bu klasöre taşınmadan önce üretildi. `generate_reports step23` artık yeni klasörü üretir; buradakiler
>   yeniden üretilmez.


Kararlar: ILERLEME.md → K28 (kullanıcı) ve mdDosyalari/verilenKararlarAdim23.md (D1–). Ham veri git dışında (`code/artifacts/step23/raw.noindex/`); buradaki her görsel yalnızca `data/` klasörlerinden `python -m benchmark.generate_reports step23` ile üretilir.

| Klasör | İçerik |
|---|---|
| `figures/`, `tables/`, `data/` | Yük profili, kalibrasyon (`step23_calibration.json`), bütün denemeler (`step23_runs.csv`) |
| [`bellek/`](bellek/README.md) | Sonuç deposunun istek başına belleği; profilin belleğe göre seçimi (D8) |
| [`oncelik/`](oncelik/README.md) | Sınıra yakınların doğrulamada önceliği: açık ↔ kapalı (K27 #10, D1) |
| [`e2e/`](e2e/README.md) | 2'şer saatlik uzun koşum: S3 / S2 / S1 (spec §7.3) |

Kök grafik ve tablolar:

| Dosya | Ne gösteriyor |
|---|---|
| `figures/F1_yuk_profili.png` | Bir döngünün hız eğrisi: K28 profili ↔ uygulanan |
| `tables/T1_kalibrasyon_profil` | Kalibrasyon ve profiller |
| `tables/T2_protokol` | Bütün denemeler ve geçerlilik |
