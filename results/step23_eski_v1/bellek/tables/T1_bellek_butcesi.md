<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Broker belleği ve profilin seçimi (D8)**

| Ölçü | Değer |
|---|---|
| İstek başına (used_memory artışı / istek) | 3,54 KB |
| Ön açıklama sunulan kayıt (MEMORY USAGE) | 3,76 KB |
| Sunulamayan kayıt | 2,19 KB |
| Bildirim olayı | 119 B |
| VM'de kullanılabilir (ölçüm başı → en az) | 1.041 → 525 MB |
| Bütçe (512 MB × 0,8) | 410 MB → en çok 118.619 kayıt / 20 dk |
| K28 profilinin en kötü 20 dk'sı | 265.860 kayıt |
| Uygulanan profilin en kötü 20 dk'sı | 117.810 kayıt |
| Spec'in 48 sa TTL'iyle (ortalama hızda) | ~45 GB |

*Sonuç deposu noeviction Redis'te: kapasite ≈ hız × TTL × istek başına bayt.*
