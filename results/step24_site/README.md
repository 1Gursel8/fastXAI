# Adım 24 — Arayüzün (Streamlit) ekran görüntüleri

Kararlar: ILERLEME.md → K29, K31, K32 ve mdDosyalari/verilenKararlarAdim24.md. Görüntüler çalışan siteden `python -m benchmark.site_screenshots` ile alındı (Playwright + Mac'teki Chrome, başsız; görüntüleme alanı 1600×1000, ölçek 1,5). Site: Canlı yığını (S3 yapılandırması + istek başına sistem) + arayüz konteyneri (`python -m benchmark.site_host up`). Commit: `df3ca76` (commit edilmemiş değişiklik vardı).

**Canlı sayfa süreleri gösterimdir, ölçüm değil** (tek istek, ısınma istekleriyle). Yük altındaki ölçümler adım 22–23'te (`results/step22_karsilastirmalar/`, `results/step23_uctan_uca/`).

| Dosya | Ne gösteriyor | Alındığı an |
|---|---|---|
| `01_canli_bos.png` | Canlı sayfa açılışta: başvuru seçimi (test kümesinden kimlik ya da rastgele) | 2026-10-29 05:07:57 |
| `02_canli_basvuru.png` | Başvuru 100006 yüklendi: düzenlenebilir alanlar (6 benzerlik özniteliği mavi işaretli) ve sistem seçimi | 2026-10-29 05:08:00 |
| `03_canli_sureler_100006.png` | Başvuru 100006 (onaylanan başvuru; S3'te ön açıklama sunuluyor ve doğrulamada ana neden aynı çıkıyor): üç sistemin süreleri yan yana (ilk yanıt, açıklama hazır, kendi doğrulanmış açıklaması) | 2026-10-29 05:08:10 |
| `03_canli_tam_100006.png` | Başvuru 100006: sayfanın tamamı (sistem kartları, açıklamalar, sunucu tarafı süreler) | 2026-10-29 05:08:12 |
| `04_canli_sureler_100019.png` | Başvuru 100019 (reddedilen başvuru; S3'te ön açıklama sunuluyor, doğrulamada ana neden değişiyor (güncelleme)): üç sistemin süreleri yan yana (ilk yanıt, açıklama hazır, kendi doğrulanmış açıklaması) | 2026-10-29 05:08:19 |
| `04_canli_tam_100019.png` | Başvuru 100019: sayfanın tamamı (sistem kartları, açıklamalar, sunucu tarafı süreler) | 2026-10-29 05:08:21 |
| `05_canli_sureler_100009.png` | Başvuru 100009 (onaylanan başvuru; S3'te ön açıklama sunulamıyor, açıklama acil kuyrukta hesaplanıyor): üç sistemin süreleri yan yana (ilk yanıt, açıklama hazır, kendi doğrulanmış açıklaması) | 2026-10-29 05:08:28 |
| `05_canli_tam_100009.png` | Başvuru 100009: sayfanın tamamı (sistem kartları, açıklamalar, sunucu tarafı süreler) | 2026-10-29 05:08:30 |
| `10_senaryo_ust.png` | Yük senaryosu: iki profil (S1 altı / S1 üstü), çalıştırıcı durumu | 2026-10-29 05:10:13 |
| `11_senaryo_sonuc_tam.png` | Son tamamlanan senaryonun sonucu: tepe dönemindeki süreler (p50/p95/p99), özet tablo, zaman serileri | 2026-10-29 05:10:15 |
| `12_senaryo_kayitli_s1_alti.png` | Kayıtlı ölçüm (adım 23 tepe-vadi, 3 tekrarın ortancası), S1 altı profil | 2026-10-29 05:10:22 |
| `13_senaryo_kayitli_s1_ustu.png` | Kayıtlı ölçüm (adım 23 tepe-vadi), S1 üstü profil | 2026-10-29 05:10:28 |
| `14_senaryo_suruyor.png` | Senaryo (s1_alti) sürerken canlı ilerleme: aşama, acil kuyruk ve bekleyen doğrulamalar (S3, tepe dönemi) | 2026-10-29 04:39:29 |
| `20_bulgular_ozet.png` | Bulgular: özet | 2026-10-29 05:09:00 |
| `210_bulgular_bolum01.png` | Bulgular, bölüm başlığı ve ilk bulgu: 1. Temel hipotez: benzer başvuruların açıklamaları da benzer mi? (adım 9) | 2026-10-29 05:09:01 |
| `211_bulgular_bolum02.png` | Bulgular, bölüm başlığı ve ilk bulgu: 2. Çevrimdışı doğruluk: ön açıklama ne sıklıkta ve ne kadar doğru verilebiliyor? (adım 11–13) | 2026-10-29 05:09:02 |
| `212_bulgular_bolum03.png` | Bulgular, bölüm başlığı ve ilk bulgu: 3. KD-Tree arama motoru: C++ mı, scipy mi, saf Python mı? (adım 18–19) | 2026-10-29 05:09:04 |
| `213_bulgular_bolum04.png` | Bulgular, bölüm başlığı ve ilk bulgu: 4. Eşik seçimi ve ideal Fast-XAI: kapsam %45,5 → %81,8 (adım 20, 22) | 2026-10-29 05:09:05 |
| `214_bulgular_bolum05.png` | Bulgular, bölüm başlığı ve ilk bulgu: 5. Asenkron mimari ve iki aşamalı model (adım 14–17) | 2026-10-29 05:09:07 |
| `215_bulgular_bolum06.png` | Bulgular, bölüm başlığı ve ilk bulgu: 6. Docker'da tekrar: aynı sonuçlar, Linux'a özgü bulgular (adım 21) | 2026-10-29 05:09:08 |
| `216_bulgular_bolum07.png` | Bulgular, bölüm başlığı ve ilk bulgu: 7. Üç sistem yük altında: S1 senkron TreeSHAP, S2 asenkron önbelleksiz, S3 Fast-XAI (adım 22–23) | 2026-10-29 05:09:09 |
| `217_bulgular_bolum08.png` | Bulgular, bölüm başlığı ve ilk bulgu: 8. Ek önemli bulgular | 2026-10-29 05:09:10 |
| `218_bulgular_bolum09.png` | Bulgular, bölüm başlığı ve ilk bulgu: Sınırlılıklar (genel) | 2026-10-29 05:09:11 |
| `219_bulgular_bolum10.png` | Bulgular, bölüm başlığı ve ilk bulgu: Gelecek çalışmalar | 2026-10-29 05:09:12 |
| `30_rapor.png` | Rapor: results/ altındaki bütün tablo ve grafikler (adım ve bölüm seçimi) | 2026-10-29 05:09:17 |
| `40_hakkinda.png` | Hakkında: üç sistem ve çalışan servisten canlı okunan ayarlar (motor, eşikler, kapılar, doğrulama, sürümler) | 2026-10-29 05:09:23 |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `senaryo_s1_alti/KAYNAK.txt` | Senaryonun ham veri klasörü (~/fastxai_raw.noindex/step24/senaryo/) |
| `senaryo_s1_alti/S1_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_alti/S1_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `senaryo_s1_alti/S2api4_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_alti/S2api4_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `senaryo_s1_alti/S3api4_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_alti/S3api4_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `senaryo_s1_ustu/KAYNAK.txt` | Senaryonun ham veri klasörü (~/fastxai_raw.noindex/step24/senaryo/) |
| `senaryo_s1_ustu/S1_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_ustu/S1_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `senaryo_s1_ustu/S2api4_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_ustu/S2api4_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `senaryo_s1_ustu/S3api4_seconds.csv` | Yük senaryosunun saniyelik serisi |
| `senaryo_s1_ustu/S3api4_summary.json` | Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek) |
| `step24_ui_session.csv` | Arayüz oturum kaydı (K19 §4): her Canlı gönderimi, sistem, süreler, ilk ana neden |

## Yük senaryosu sonucu (gösterim; tek koşum, tepe dönemi p95)

| Profil | Sistem | İlk yanıt | Açıklama hazır | Kendi açıklaması | Hata | Protokol |
|---|---|---|---|---|---|---|
| S1 altı (840/sn) | S3 Fast-XAI | 52,0 ms | 48,1 ms | 126,8 sn | 0 | geçerli |
| S1 altı (840/sn) | S2 asenkron önbelleksiz | 61,7 ms | 8.690,3 ms | 8.690,3 ms | 0 | geçerli |
| S1 altı (840/sn) | S1 senkron saf TreeSHAP | 8,6 ms | 8,6 ms | 8,6 ms | 0 | geçerli |
| S1 üstü (1.380/sn) | S3 Fast-XAI | 137,1 ms | 127,1 ms | 240,6 sn | 0 | geçerli |
| S1 üstü (1.380/sn) | S2 asenkron önbelleksiz | 22,9 sn | 53,2 sn | 53,2 sn | 6200 | GEÇERSİZ |
| S1 üstü (1.380/sn) | S1 senkron saf TreeSHAP | 25,7 sn | 25,7 sn | 25,7 sn | 7151 | GEÇERSİZ |

Aşırı yükte (S1 üstü) S1 ve S2'nin koşumları protokole göre geçersiz: sistem kırılınca istemcinin zamanlaması bozulur (adım 23 D15). İlk S1 altı koşumu ekran görüntüsü alma işi yüzünden geçersizdi ve yeniden koşuldu (verilenKararlarAdim24 D8).
