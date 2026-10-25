# Adım 21 — Docker'da tekrarlanan ölçümler (yerel ölçümlerden ayrı)

Kullanıcı kararları: K23 (#1, #5, #8) ve K26 ([ILERLEME.md](../../mdDosyalari/ILERLEME.md)). Bu klasör yalnızca Docker ölçümlerini ve yerel ↔ Docker karşılaştırmalarını içerir; yerel `results/stepNN_…` klasörlerine dokunulmaz.

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.docker_host run` (ölçüm, ~7 sa), `.venv/bin/python -m benchmark.compose_check host` (Compose doğrulaması), `.venv/bin/python -m benchmark.docker_compare` ve `.venv/bin/python -m benchmark.generate_reports step21` (görseller).

Kol adları: `motor_<scipy|cpp_custom>/indeks_<t015|adim20>` (motor × indeks, 2×2) · `tum_motorlar/indeks_<…>` (betik motorları kendi içinde karşılaştırır) · `motor_<…>/indeksi_kendisi_kurar` (adım 20) · `tek_kol` · `cpu_sinirli_4/…` (cpus = 4). `t015` = adım 13–19'un yerel ölçümlerinin indeksi, `adim20` = şimdiki indeks.

| Klasör | Kollar | Grafik | Tablo |
|---|---|---|---|
| `compose/` | — | 1 | 2 |
| `karsilastirma/` | — | 5 | 11 |
| `platform_belirlenimcilik/` | `tek_kol` | 0 | 0 |
| `step13_cevrimdisi_dogruluk/` | `tum_motorlar/indeks_adim20`, `tum_motorlar/indeks_t015` | 0 | 2 |
| `step14_api/` | `motor_cpp_custom/indeks_adim20`, `motor_cpp_custom/indeks_t015`, `motor_scipy/indeks_adim20`, `motor_scipy/indeks_t015` | 4 | 8 |
| `step15_asenkron_mimari/` | `cpu_sinirli_4/motor_cpp_custom/indeks_adim20`, `motor_cpp_custom/indeks_adim20`, `motor_cpp_custom/indeks_t015`, `motor_scipy/indeks_adim20`, `motor_scipy/indeks_t015`, `tek_kol` | 32 | 24 |
| `step16_iki_asamali_model/` | `motor_cpp_custom/indeks_adim20`, `motor_cpp_custom/indeks_t015`, `motor_scipy/indeks_adim20`, `motor_scipy/indeks_t015` | 36 | 28 |
| `step17_beat_sevkiyat/` | `motor_cpp_custom/indeks_adim20`, `motor_cpp_custom/indeks_t015`, `motor_scipy/indeks_adim20`, `motor_scipy/indeks_t015`, `profil_tepe_660/motor_cpp_custom/indeks_t015`, `profil_tepe_660/motor_scipy/indeks_t015` | 48 | 42 |
| `step18_cpp_kdtree/` | `tum_motorlar/indeks_adim20`, `tum_motorlar/indeks_t015` | 14 | 16 |
| `step19_motor_karsilastirma/` | `tum_motorlar/indeks_adim20`, `tum_motorlar/indeks_t015` | 16 | 16 |
| `step20_esik_optimizasyonu/` | `motor_cpp_custom/indeksi_kendisi_kurar`, `motor_scipy/indeksi_kendisi_kurar` | 18 | 18 |
| `testler/` | `tek_kol` | 0 | 0 |

`_kosumlar/`: her işin günlüğü, konteyner koşulları (`<iş>.json`), host tarafı protokol kaydı (`<iş>.host.json`) ve host CPU örnekleri; `_kosumlar/ilk_olcum/`: yeniden koşulan 3 scipy sevkiyat kolunun ilk koşumlarının kayıtları (verileri `step17_beat_sevkiyat/<kol>/data/ilk_olcum/`).

Yalnızca veri taşıyan kolların görselleri `karsilastirma/` altında: test paketi → `T5_testler`, Linux'ta sıfırdan boru hattı (`platform_belirlenimcilik/`) → `T4_parite` ve `T10_platform_belirlenimcilik`, CPU sınırı (`cpu_sinirli_4/`) → `T9_cpu_siniri`, adım 13 kolları → `T4_parite` (ve kol başına `T1_ozet`), yeni geçerlilik ölçütleri → `T11_protokol_isaretleri`.

## karsilastirma/

| Dosya | İçerik |
|---|---|
| `F1_ortam_orani` | Docker / yerel oranı, aynı motor ve indeks (süre göstergeleri) |
| `F2_gecikmeler_yan_yana` | Ana gecikmeler: yerel ve Docker'ın dört kolu |
| `F3_sevkiyat` | Adım 17: aynı profil ve ayarlı profil (660/sn), yerel ↔ Docker |
| `F4_isci_havuzlari` | Celery havuzları: prefork Linux'ta çalışıyor |
| `F5_host_cpu` | Her işte VM dışı host CPU'su (ölçüm protokolü) |
| `T1_ortam_farki` / `T2_motor_farki` / `T3_indeks_farki` | Bütün göstergeler: ortam, motor ve indeks farkı |
| `T4_parite` | Belirlenimci sonuçlar Docker ↔ macOS; boru hattı dosyaları |
| `T5_testler` | Test paketi Docker'da |
| `T6_kosumlar` | İşler, denemeler, geçerlilik, host CPU |
| `T7_kararlar` / `T8_hata_kaydi` | Kararlar (K26) ve düzeltilen sorunlar |
| `T9_cpu_siniri` | `cpus = 4` ↔ sınırsız |
| `T10_platform_belirlenimcilik` | Linux'ta sıfırdan eğitilen model ↔ host modeli |
| `T11_protokol_isaretleri` | Yeni geçerlilik ölçütlerinin geriye dönük işaretleri |

Veri (`karsilastirma/data/`): `step21_metrics.csv` (uzun biçim, bütün göstergeler), `step21_env_diff.csv`, `step21_engine_diff.csv`, `step21_index_diff.csv`, `step21_parity.csv`, `step21_pytest.csv`, `step21_runs.csv`, `step21_dispatch_protocol_flags.csv`; `yerel/`: adım 14'ün yerel kayıtları ve macOS'ta kurulan T = 0,15 varyantının çevrimdışı sonucu (provenance.json).
