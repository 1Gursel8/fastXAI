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
| [ILERLEME.md](mdDosyalari/ILERLEME.md) | Spec'i revize eden netleştirilmiş kararlar (K1–K10) ve kod kuralları |

## Kurulum

```bash
cd code
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
```

**Veri seti:** [Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk/data)
yarışmasından `application_train.csv` dosyası indirilip `dataset/` klasörüne konur. Veri seti
boyutu (166 MB) ve lisansı nedeniyle depoda yer almaz.

## Çalıştırma

Adımlar sırayla çalıştırılır; her adım çıktısını `code/artifacts/` altına yazar.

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
.venv/bin/python -m benchmark.offline_eval         # Adım 13: çevrimdışı doğruluk (test)
# Faz C — servis ve asenkron mimari
.venv/bin/uvicorn app.api.main:app --port 8000      # Adım 14: FastAPI servisi (/docs: etkileşimli belge)
.venv/bin/python -m benchmark.api_latency           # Adım 14: aşama bazında gecikme
.venv/bin/python -m benchmark.api_examples          # Adım 14: örneklerde KD-Tree ile TreeSHAP
.venv/bin/python -m benchmark.verification_cost     # Doğrulama oranının CPU maliyeti (ön ölçüm)

.venv/bin/python -m pytest -q tests/               # testler
```

## Durum

Faz A (veri, model, TreeSHAP) ve Faz B (hipotez testi, KD-Tree, indeks, çevrimdışı doğruluk)
tamamlandı; Faz C'nin ilk adımı (FastAPI servisi, adım 14) bitti. Test kümesinde başvuruların
%45,5'ine ön açıklama anında sunuluyor; bunlarda en belirleyici neden %75,3 oranında doğru. Aynı
başvuru için KD-Tree araması TreeSHAP'tan ~40 kat, uçtan uca önbellek yolu ~8,5 kat hızlı. Güncel
durum ve bulgular için [ILERLEME.md](mdDosyalari/ILERLEME.md).
