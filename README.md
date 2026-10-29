# Fast-XAI Framework

Kredi başvurusu değerlendirmesinde kullanılan XGBoost modellerinin TreeSHAP açıklamalarını,
benzer risk profilleri için önceden hesaplanmış açıklamaları bir KD-Tree üzerinden yeniden
kullanarak hızlandıran bir çerçeve (bitirme projesi).

Araştırma sorusu: *Normalize edilmiş öznitelik uzayındaki yakınlık, TreeSHAP açıklama
vektörlerinin yakınlığı için hangi koşullarda ve hangi hata payıyla geçerli bir vekil gösterge
oluşturur?*

## Belgeler

| Belge | İçerik |
|---|---|
| [mdDosyalari/proje_amaci.md](mdDosyalari/proje_amaci.md) | Proje önerisi: amaç, literatür, yöntem, değerlendirme planı |
| [mdDosyalari/TECHNICAL_SPEC.md](mdDosyalari/TECHNICAL_SPEC.md) | Teknik spesifikasyon |
| [mdDosyalari/ILERLEME.md](mdDosyalari/ILERLEME.md) | Adım planı, tasarım kararları ve her adımın ayrıntılı raporu |
| [mdDosyalari/step9_results.md](mdDosyalari/step9_results.md) | Temel hipotez testinin (adım 9) yöntem, sonuç ve yorumlarının ayrıntılı kaydı |
| [mdDosyalari/step15_results.md](mdDosyalari/step15_results.md) | Asenkron mimarinin (adım 15) bileşenleri, kararları, worker havuzu, ölçümleri ve gecikme incelemesi |
| [mdDosyalari/step17_results.md](mdDosyalari/step17_results.md) | Kilitli periyodik doğrulama sevkiyatı (adım 17): geri basınç kavramı, örnek senaryo, ölçüm yöntemi ve sonuçların yorumu |
| [results/](results/README.md) | **Rapor çıktıları:** adım 9, 13, 15–23'ün grafik ve tablo PNG'leri, Markdown tabloları ve verisi (adım 21: `step21-docker/`, adım 22: `step22_karsilastirmalar/`, adım 23: `step23_uctan_uca/`, ilk ölçüm arşivi `step23_eski_v1/`); adım 24: arayüzün ekran görüntüleri `step24_site/` |
| [mdDosyalari/verilenKararlar.md](mdDosyalari/verilenKararlar.md) | Kullanıcı yokken önerilen hâliyle uygulanan kararlar (adım 17): neden gerekti, seçenekler, gerekçe, geri alma |
| [mdDosyalari/verilenKararlarAdim22.md](mdDosyalari/verilenKararlarAdim22.md) | Adım 22'de kullanıcı yokken uygulanan kararlar (D1–D12) ve denetimde düzeltilenler |
| [mdDosyalari/verilenKararlarAdim23.md](mdDosyalari/verilenKararlarAdim23.md) | Adım 23'te kullanıcı yokken uygulanan kararlar ve sapmalar (D1–D17) |
| [mdDosyalari/adim24Plan.md](mdDosyalari/adim24Plan.md) | Adım 24'ün (rapor + Streamlit arayüzü) planı ve kullanıcı kararları (K29, K31) |
| [mdDosyalari/verilenKararlarAdim24.md](mdDosyalari/verilenKararlarAdim24.md) | Adım 24'ün kararları (K32) ve kullanıcı yokken verilenler (D1–) |
| [ILERLEME.md](mdDosyalari/ILERLEME.md) | Spec'i revize eden netleştirilmiş kararlar (K1–K27; K28–K30 ILERLEME'de) ve kod kuralları; yeni oturum için devam rehberi |

## Kurulum

```bash
cd code
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
.venv/bin/python -m app.core.build_cpp      # C++ KD-Tree modülü (adım 18; CMake ve bir C++17 derleyicisi gerekir)
```

C++ modülü için `cmake` gerekir (macOS: `brew install cmake`; derleyici Xcode Command Line Tools ile gelir).
Modül derlenemezse sistem `scipy` motoruyla çalışır (`FASTXAI_USE_CPP=0`); testler bu durumda C++ testlerini atlar.

**Redis (adım 15+):** yerel çalışma için `redis-server` kurulu olmalı (macOS: `brew install redis`).
Redis olmadan servis adım 14 davranışıyla çalıştırılabilir: `config.yaml` → `api.explain_mode: sync`,
`api.result_store: memory`.

**Docker (adım 21+):** Docker Desktop (Compose v2) gerekir; VM'ye en az 4 GB bellek (bu projede 8 CPU, 4 GB). Konteynerler
`code/artifacts/` ve `dataset/`'ı host'tan salt okunur bağlar; Docker ölçümlerinden önce artifact'lar host'ta üretilmiş
olmalı (aşağıdaki adım 1–13).

**Veri seti:** [Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk/data)
yarışmasından `application_train.csv` dosyası indirilip `dataset/` klasörüne konur. Veri seti
boyutu (166 MB) ve lisansı nedeniyle depoda yer almaz.

## Çalıştırma

Adımlar sırayla çalıştırılır; her adım çıktısını `code/artifacts/` altına yazar. Config şimdiki sistemi, yani **adım 22'nin
ideal Fast-XAI'sini** tanımlar: d 6, kümeleme ölçeği 0,25, indeks fit + centroid_pool, ağaç başına eşik ve Wilson kapı,
`cpp_custom` motoru, `leaf_size` 16. Adım 7–13 komutları bu yüzden ideal indeksi kurar; `offline_eval centroid_pool` artık
çalışmaz (havuz indeksin içinde). Eski adımların kayıtlı ölçümleri başka config'lerle alındı (adım 13–19: T = 0,15, d 10,
scipy; adım 20–21: adım 20 eşikleri). Aynı koşulda yeniden üretim için ilgili commit'i ayrı bir worktree'de açın, örneğin
`git worktree add ../fastxai_adim21 0566071`; bkz. ILERLEME.md → "Artifact'lar git'te değil".

```bash
cd code
# Faz A — veri ve model
.venv/bin/python -m app.pipeline.data_loading      # Adım 1: yükleme + deterministik temizlik
.venv/bin/python -m app.pipeline.splitting         # Adım 2: fit / val / centroid_pool / test bölmesi
.venv/bin/python -m app.pipeline.preprocessing     # Adım 3: one-hot
.venv/bin/python -m app.models.xgboost_model       # Adım 4: XGBoost eğitimi
.venv/bin/python -m app.models.decision            # Adım 5: karar eşiği + log-odds sınır bandı
.venv/bin/python -m app.tasks.shap_engine          # Adım 6: TreeSHAP motoru ve maliyet ölçümü
# Faz B — hipotez ve indeks
.venv/bin/python -m app.pipeline.feature_selection # Adım 7: öznitelik seçimi (IG → VIF → oran)
.venv/bin/python -m app.pipeline.normalization     # Adım 8: X_index (Min-Max + kırpma + sentinel)
.venv/bin/python -m benchmark.hypothesis_test      # Adım 9: temel hipotez testi (A/B/C/D)
.venv/bin/python -m benchmark.kdtree_check         # Adım 10: KD-Tree motorları (parite, hız)
.venv/bin/python -m app.core.index_builder         # Adım 11: statik indeks (centroid'ler, SHAP, marj)
.venv/bin/python -m benchmark.cluster_scale_sweep  # Adım 11: kümeleme ölçeği taraması (val)
.venv/bin/python -m benchmark.class_balance        # Adım 12: sınıf oranı ve havuz genişletme deneyi
.venv/bin/python -m benchmark.gate_selection       # Adım 13: ağaç başına marj kapısı seçimi (val)
.venv/bin/python -m benchmark.offline_eval         # Adım 13: çevrimdışı doğruluk (test; ideal sistemde kapsam %81,8 beklenir)
# Faz C — servis ve asenkron mimari (yerel; Docker adım 21'de)
.venv/bin/python -m app.tasks.redis_local start     # Adım 15: iki Redis (broker 6380, cache 6381)
.venv/bin/python -m app.tasks.workers_local start   # Adım 15–17: 4 acil + 1 doğrulama worker'ı + sevkiyat worker'ı + Beat (Celery, solo)
.venv/bin/uvicorn app.api.main:app --port 8000      # Adım 14–15: FastAPI servisi (/docs: etkileşimli belge)
.venv/bin/python -m benchmark.api_latency           # Adım 14: aşama bazında gecikme
.venv/bin/python -m benchmark.api_examples          # Adım 14: örneklerde KD-Tree ile TreeSHAP
.venv/bin/python -m benchmark.verification_cost     # Doğrulama oranının CPU maliyeti (ön ölçüm)
.venv/bin/python -m benchmark.async_check           # Adım 15: asenkron akış (önce: workers_local start --no-dispatch)
.venv/bin/python -m benchmark.latency_breakdown     # Adım 15: yanıt süresinin bileşenlere ayrılması
.venv/bin/python -m benchmark.worker_pool_check     # Adım 15: worker havuzu karşılaştırması (worker'lar kapalıyken)
.venv/bin/python -m app.tasks.verification status    # Adım 16–17: bekleyen doğrulamalar, kuyruklar, son sevkiyat turu (sevkiyat Beat ile otomatik)
.venv/bin/python -m benchmark.verification_check    # Adım 16: iki aşamalı model (önce: workers_local start --no-dispatch)
# Adım 17: kilitli periyodik sevkiyat ölçümü (worker'ları kendisi açar; ~30 dk; uyku engellenmeli)
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.dispatch_check
# Faz D — performans
.venv/bin/python -m app.core.build_cpp              # Adım 18: C++ KD-Tree modülünü derle (CMake + pybind11)
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.cpp_check   # Adım 18: parite + ilk hız ölçümü
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare   # Adım 19: üç yönlü motor karşılaştırması ve seçim
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.threshold_search # Adım 20: golden-section eşik seçimi (~33 dk)
.venv/bin/python -m benchmark.gate_selection        # Adım 20 sonrası: eşik değişince kapılar val'de yeniden (önce index_builder)
# Adım 21 — Docker (Docker Desktop açık olmalı)
docker compose build && docker compose up -d       # bütün sistem: 2 Redis + API (:8000) + 4 acil + 1 doğrulama worker'ı + sevkiyat + Beat
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.docker_host run       # adım 14–20 ölçümleri Docker'da (~4–7 sa)
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.compose_check host    # Compose uçtan uca doğrulaması
.venv/bin/python -m benchmark.docker_compare        # yerel ↔ Docker karşılaştırma verisi (ardından generate_reports step21)
# Adım 22 — bileşen taramaları, ideal seçim, S1/S2/S3 (ayrıntı: ILERLEME.md → adım 22 "Nasıl çalıştırılır")
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.ablation phase1        # ~7 sa, kaldığı yerden devam
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.ideal_selection phase2
.venv/bin/python -m benchmark.ideal_selection select && .venv/bin/python -m benchmark.ideal_selection install
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.system_compare run    # Docker yük ölçümleri (önce build, payloads, calibrate)
.venv/bin/python -m benchmark.system_summary
# Adım 23 — uçtan uca yük ölçümleri (Docker; ayrıntı: ILERLEME.md → adım 23 "Nasıl çalıştırılır"; ~20 sa)
.venv/bin/python -m benchmark.system_compare payloads && .venv/bin/python -m benchmark.e2e_compare payloads   # yük gövdeleri
.venv/bin/python -m benchmark.e2e_compare build      # fastxai:step22 imajı (app/ kodu değiştiyse yeniden)
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_compare calibrate  # ilk ölçümün kalibrasyonu + bellek ölçümü (öncelik profili)
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_compare priority   # sınıra yakınlara öncelik: açık ↔ kapalı
FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.e2e_load all   # kalibrasyon → plan → tarama → tepe-vadi → dayanıklılık
.venv/bin/python -m benchmark.e2e_summary priority && .venv/bin/python -m benchmark.k30_summary   # results/step23_uctan_uca verisi
# Adım 24 — Streamlit arayüzü (beş sayfa; ayrıntı: ILERLEME.md → adım 24)
.venv/bin/python -m benchmark.site_host build && .venv/bin/python -m benchmark.site_host up   # → http://localhost:8501
nohup .venv/bin/python -m benchmark.site_host serve &        # yük senaryosu çalıştırıcısı (127.0.0.1:8610)
.venv/bin/python -m benchmark.site_screenshots             # ekran görüntüleri → results/step24_site/
.venv/bin/python -m benchmark.site_host down
# Rapor görselleri ve kapatma
.venv/bin/python -m benchmark.export_results step13 step15  # eski adımların kayıtlı ölçümlerini results/'a aktar
.venv/bin/python -m benchmark.generate_reports       # results/ altındaki bütün görselleri kayıtlı veriden yeniden üret
.venv/bin/python -m app.tasks.workers_local stop    # kapatma
.venv/bin/python -m app.tasks.redis_local stop

.venv/bin/python -m pytest -q tests/               # testler
```

## Durum

Faz A (veri, model, TreeSHAP) ve Faz B (hipotez testi, KD-Tree, indeks, çevrimdışı doğruluk)
tamamlandı. Faz C de bitti (yerel): FastAPI servisi (adım 14), Celery + iki Redis ile asenkron akış (adım 15,
yerel), iki aşamalı model (adım 16) ve Beat ile kilitli periyodik doğrulama sevkiyatı (adım 17; geri basınç,
son tarih). Ön açıklama sunulamayan istek anında `pending` döner, gerçek
TreeSHAP acil kuyrukta hesaplanır; ön açıklama alan kullanıcının açıklaması arka planda doğrulanır ve ana
neden değiştiyse güncellenir (canlı kritik tutarsızlık %24,8, çevrimdışı ölçümle birebir aynı); doğrulamalar
acil kuyruk derinken bekletilip yük düşünce sevk edilir. Faz D'den C++ KD-Tree motoru (adım 18) Python motorlarıyla bit düzeyinde aynı sonucu veriyor; üç yönlü
karşılaştırmada (adım 19) seçildi: tekil sorgu p50 6,4 µs (scipy 45,9, saf Python 390 µs); sistem motoru `cpp_custom`. Benzerlik eşiği golden-section (C++) ile ağaç başına seçildi (adım 20): onay 0,0793,
red 0,0923 (önceki 0,15).

**Adım 22:** bütün bileşenler karşılaştırıldı ve ideal Fast-XAI seçildi: d = 6 öznitelik, kümeleme ölçeği 0,25, indeks
centroid havuzuyla genişletilmiş, kapı güvenlik paylı (Wilson %95 üst sınır ≤ %25). **Test kümesinde başvuruların %81,8'ine
ön açıklama anında sunuluyor, kritik tutarsızlık %24,5.** Docker'da aynı 6 çekirdekte S3, tepe yükte S2'ye göre tepe CPU'yu
%21 (API 4 süreçle %46) azaltıyor ve açıklamayı p95'te 9,5 sn yerine 123 ms (4 API: 4,7 ms) içinde veriyor; ayrıntı ve sınırlılıklar
ILERLEME.md adım 22 raporunda ve `results/step22_karsilastirmalar/`.

Adım 20 sonrasında test kümesinde başvuruların %57,9'una ön açıklama anında sunuluyordu (adım 20'den önce %45,5); bunlarda en belirleyici
neden %74,3 oranında doğru. KD-Tree araması TreeSHAP'tan scipy ile ~40 kat, C++ ile ~290–360 kat hızlı; uçtan uca önbellek yolu
~8,5 kat hızlı (adım 14).

Docker Compose ile bütün sistem tek komutla ayağa kalkıyor (adım 21); adım 14–20'nin ölçümleri Docker'da (Linux)
tekrarlandı: doğruluk bit düzeyinde aynı, süreler çoğunlukla biraz daha iyi (`results/step21-docker/`).

**Adım 23:** üç sistem Docker'da aynı istek akışıyla yük altında karşılaştırıldı (yük taraması, tepe-vadi, 2'şer saatlik
dayanıklılık). Gecikme ölçütünü sağlayan en yüksek hız S3 (Fast-XAI) 940, S1 (senkron TreeSHAP) 940, S2 (asenkron
önbelleksiz) 550 istek/sn; aşırı yükte S3 çok daha az hata ve gecikmeyle bozuluyor, aynı yükte S2'nin yarısı kadar CPU kullanıyor.
Bedeli: kullanıcının kendi doğrulanmış açıklaması yük arttıkça dakikalarca gecikiyor; karar sınırına yakın ön açıklamalar öne
alınarak onların doğrulaması p95 ~5,6 sn'ye indirildi. 2 saatlik koşumlarda sızıntı ya da birikme yok. Ayrıntı ve sınırlılıklar
ILERLEME.md adım 23 raporunda ve `results/step23_uctan_uca/`.

**Adım 24:** Streamlit arayüzü (`code/dashboard/`, Docker'da ayrı konteyner): **Canlı** (aynı başvuruya üç sistemin yanıtı ve
süreleri yan yana), **Yük senaryosu** (kısa tepe-vadi, her sistem kendi yığınıyla; ayrıca adım 23'ün kayıtlı ölçümü),
**Bulgular** (38 bulgu: görsel + soru, yöntem, sayılarla bulgu, yorum, sınırlılık), **Rapor** (bütün `results/` çıktıları),
**Hakkında** (çalışan servisin ayarları canlı). Ekran görüntüleri `results/step24_site/`.

**Durum:** plandaki 24 adımın hepsi tamamlandı. Güncel durum, bulgular ve kararlar için [ILERLEME.md](mdDosyalari/ILERLEME.md).
