# Adım 15 — Celery, iki Redis ve msgpack: asenkron mimari, rapor çıktıları

Üretim: `benchmark.async_check`, `benchmark.latency_breakdown` (+ `cold`), `benchmark.worker_pool_check` (ölçüm); `benchmark.export_results step15`; `benchmark.generate_reports step15`. Ayrıntılı anlatım: [step15_results.md](../../mdDosyalari/step15_results.md); kararlar K18.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_akis_semasi.png` | Senkron ve asenkron akış | Mimari |
| `F2_ilk_yanit_sync_async.png` | Aynı koşullarda ilk yanıt: sync ↔ async | Ana sonuç |
| `F3_kuyruk_birikimi.png` | Yüksüz/patlama, 4/1 worker: ilk yanıt sabit, sonuç gecikiyor | Asenkron mimarinin özü |
| `F4_bilesen_dokumu.png` | Bekleyen isteğin süresinin bileşenleri, beş koşul | 1,5–5,7 ms incelemesi |
| `F5_islemci_bosta_uyuma.png` | Ayırt edici deney: sleep ↔ meşgul bekleme | Ölçüm yöntemi (K19 kuralı) |
| `F6_worker_havuzlari.png` | prefork / threads / solo karşılaştırması | Tasarım kararı (K18) |
| `F7_baglanti_isitma.png` | Isıtmanın ilk isteklere etkisi | İyileştirme |
| `F8_yuk_altinda_beklenti.png` | Kuyruk modeliyle yük altında beklenen fark (ölçüm değil) | Tartışma / adım 22–23 hipotezi |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kararlar` | K18 kararları |
| `T2_yuksuz_ve_patlama` | Yüksüz ve patlama koşumları |
| `T3_bilesen_dokumu` | Koşullara göre süre ve bileşenler |
| `T4_worker_havuzlari` | Havuz karşılaştırması |
| `T5_baglanti_isitma` | Isıtma |
| `T6_mesaj_bellek_parite` | Mesaj, bellek, dedup, parite |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step15_async_report_{4w,1w}.json` | async_check özetleri |
| `step15_latency_breakdown.json` | Süre ayrıştırması (7 koşul + saf CPU) |
| `step15_warm_up.json` | Isıtma açık/kapalı soğuk başlangıç |
| `step15_worker_pools.json` | Havuz karşılaştırması (yeniden ölçüldü) |
| `provenance.json` | Aktarılan dosyaların kaynağı |
