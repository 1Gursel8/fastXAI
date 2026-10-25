#!/bin/sh
# Adım 21 — Konteyner açılışı: host'un artifact'ları SALT OKUNUR bağlanır (/host_artifacts) ve gereken kısım
# konteynerin kendi (yazılabilir) artifacts/ klasörüne kopyalanır (kullanıcı kararı: aynı model ve indeks → yerel ile
# adil karşılaştırma). Betikler artifacts/reports, artifacts/redis, artifacts/workers altına yazabilir; host'taki
# dosyalara hiçbir şey yazılmaz.
set -e
SRC=/host_artifacts
DST=/work/code/artifacts
if [ -d "$SRC/model" ] && [ ! -f "$DST/.prepared" ]; then
  mkdir -p "$DST/reports"
  for item in model splits index preprocessor.json scaler_bounds.json selected_features.json; do
    cp -r "$SRC/$item" "$DST/"
  done
  # adım 13–20 betiklerinin okuduğu kayıtlar (kapı seçimi, çevrimdışı sonuçlar); alt klasörler (quick vb.) kopyalanmaz
  find "$SRC/reports" -maxdepth 1 -type f \( -name '*.json' -o -name '*.csv' \) -exec cp {} "$DST/reports/" \;
  date -u +%Y-%m-%dT%H:%M:%SZ > "$DST/.prepared"
fi
exec "$@"
