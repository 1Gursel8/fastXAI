# Adım 17 — Kilitli periyodik doğrulama sevkiyatı (Beat, geri basınç, son tarih): rapor çıktıları

Üretim: `.venv/bin/python -m benchmark.dispatch_check` (ölçüm + bu çıktılar, ~30 dk; `FASTXAI_CAFFEINATED=1 caffeinate -dimu` ile) ya da yalnızca görseller
için `.venv/bin/python -m benchmark.generate_reports step17`. Koşullar: Profil: 20 sn × 100/sn → 15 sn × 600/sn → 25 sn × 100/sn → 15 sn × 600/sn → 35 sn × 100/sn · 1 acil + 1 doğrulama worker'ı + sevkiyat + Beat · ölçüm için kısaltıldı: Beat aralığı 1 sn (sistemde 5), son tarih 60 sn (sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB.
Ayrıntılı anlatım (geri basınç kavramı dahil): [step17_results.md](../../mdDosyalari/step17_results.md);
kısa rapor: [ILERLEME.md → Adım 17](../../mdDosyalari/ILERLEME.md), kararlar: K21.

Üç koşul aynı istek dizisi ve zaman çizelgesiyle koşuldu: **doğrulama kapalı** (acil hattın referansı),
**geri basınç açık** (sistemin kendisi), **geri basınç kapalı** (ablation: acil kuyruk ne kadar derin olursa olsun
taze doğrulama sevk edilir). Her koşul iki kez, ters sırayla (ABC, CBA); her koşumdan önce soğuma ve arka plan
yükü denetimi, dış yükü yüksek koşum geçersiz sayılıp tekrarlandı.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_akis_semasi.png` | Beat → kilitli sevkiyat turu → son tarih / geri basınç / taze parti → doğrulama kuyruğu | Yöntem / mimari |
| `F2_zaman_serisi.png` | Gelen yük, acil kuyruk derinliği ve bekleyen doğrulamalar zaman içinde; geri basınçlı turlar | Bulgular: yük kaydırma |
| `F3_acil_hat.png` | Sunulamayan isteklerde açıklamanın hazır olması (birikimli dağılım) ve koşum başına tepe p95 | Spec: urgent_p95 açık ↔ kapalı |
| `F4_ilk_yanit.png` | Koşullara göre ilk yanıt p50 / p95 / p99 | İlk yanıt kuyruktan bağımsız |
| `F5_dogrulama_gecikmesi.png` | Doğrulama gecikmesinin dağılımı, son tarih çizgisi | Spec: verification_lag, % within SLA |
| `F6_cpu.png` | Rol başına ortalama CPU; dış yük | Kaynak kullanımı |
| `F7_kilit.png` | Kilitli ↔ kilitsiz eşzamanlı sevkiyatta çift sevk edilen kayıt | Spec testi: çift işleme yok |
| `F8_asiri_yuk_son_tarih.png` | İlk ölçüm (aşırı yük): acil kuyruk boşalmıyor, doğrulamalar son tarihte koşulsuz sevk ediliyor | Son tarih güvencesi |
| `F9_arka_plan_yuku.png` | Koşum başına bizim dışımızdaki CPU: ilk ölçüm ↔ yeni ölçüm | Yöntem: neden tekrarlandı |
| `F10_yuk_kaydirma_cpu.png` | Tepe ↔ durgun dönemde rol başına CPU: doğrulama işinin zamanda kayması | Bulgular: yük kaydırma, tepe CPU |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kosul_ozeti` | Koşul → ilk yanıt, acil hat (tepe), en büyük kuyruk, TreeSHAP, ulaşılan hız, dış CPU |
| `T2_sevkiyat_dogrulama` | Doğrulama gecikmesi, son tarih içi oran, koşulsuz sevk, geri basınçlı turlar, toplu iş boyutu, tur süresi |
| `T3_kosumlar` | Her koşum: geçerlilik, dış CPU, gecikmeler, istemci gecikmesi |
| `T4_kilit` | Kilit deneyi |
| `T5_asiri_yuk_senaryosu` | İlk ölçümün özeti (yalnızca son tarih güvencesi için) |
| `T6_kararlar` | Adım 17'nin kararları (soru → karar → gerekçe) |
| `T7_hata_kaydi` | Bulunan ve düzeltilen hatalar |
| `T8_spec_olcutleri` | Spec §4.1'in ölçütleri: beklenti ↔ ölçülen |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step17_requests.csv.gz` | Her istek (koşul, koşum, geçerlilik): ilk yanıt, yol, acil hatta hazır olma / kuyruk / TreeSHAP, doğrulama gecikmesi, sevkiyat beklemesi, toplu iş boyutu |
| `step17_snapshots.csv` | 0,25 sn'de bir: acil / doğrulama kuyruğu, bekleyen doğrulama, rol başına ve sistem CPU'su |
| `step17_dispatch_ticks.csv` | Her sevkiyat turu: kilit, koşulsuz / taze sevk, derinlikler, geri basınç, boş yer, süre |
| `step17_lock_check.csv` | Kilit deneyinin her denemesi |
| `step17_dispatch.json` | Özet ve koşullar (profil, kısaltılan süreler, arka plan denetimi, koşum listesi, model sürümü, git commit) |
| `step17_overload_*` | İlk ölçüm (aşırı yük senaryosu), aynı biçimde; `step17_overload.json` içinde neden yalnızca son tarih için kullanıldığı yazılı |
