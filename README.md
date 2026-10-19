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
.venv/bin/python -m app.pipeline.data_loading     # Adım 1: yükleme + deterministik temizlik
.venv/bin/python -m app.pipeline.splitting        # Adım 2: fit / val / centroid_pool / test bölmesi
.venv/bin/python -m app.pipeline.preprocessing    # Adım 3: one-hot
.venv/bin/python -m app.models.xgboost_model      # Adım 4: XGBoost eğitimi
.venv/bin/python -m app.models.decision           # Adım 5: karar eşiği
.venv/bin/python -m app.tasks.shap_engine         # Adım 6: TreeSHAP motoru ve maliyet ölçümü

.venv/bin/python -m pytest -q tests/              # testler
```

## Durum

Faz A (veri, model, TreeSHAP) tamamlandı. Güncel durum ve bulgular için
[ILERLEME.md](mdDosyalari/ILERLEME.md).
