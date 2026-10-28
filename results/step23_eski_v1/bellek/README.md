# Adım 23 — Bellek ölçümü: sonuç deposunun boyutu ve profilin seçimi (D8)

K28'deki profil 20 dk TTL ile 4 GB'lık VM'e sığmıyordu; bu ölçüm profili daraltma kuralının verisidir.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor |
|---|---|
| `F1_broker_bellegi.png` | Gönderilen istek ↔ broker belleği; VM'de kullanılabilir bellek |

## Tablolar (`tables/`, PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_bellek_butcesi` | İstek başına bayt, bütçe, K28 ↔ uygulanan profil |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step23_memory_probe.csv` | Saniyelik: istek sayısı, broker belleği, bekleyen doğrulamalar, AOF, VM ve konteyner belleği |
| `step23_memory_probe.json` | Koşullar, türetilmiş değerler, kayıt boyutları |
