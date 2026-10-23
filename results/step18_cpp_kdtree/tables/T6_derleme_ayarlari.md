<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Derleme ve çalışma ayarları (clang 16.0.0 (clang-1600.0.26.6))**

| Ayar | Neden |
|---|---|
| -O3 | En iyileştirme |
| -ffp-contract=off | ZORUNLU: FMA birleştirmesi yok → mesafe Python motorlarıyla bit düzeyinde aynı (F3) |
| -fno-fast-math | İşlem sırası ve IEEE davranışı korunur |
| -march=native yok | Docker'da (adım 21, linux/arm64) aynı biçimde derlenebilsin |
| -flto (pybind11) | pybind11'in Release varsayılanı (bağlama zamanı en iyileştirme) |
| double biriktirici | K13 kanonik mesafe (spec'teki float toplam yerine) |
| Toplu sorguda GIL bırakılır | Hesap sırasında diğer Python iş parçacıkları çalışabilir |
| Tek iş parçacığı | scipy (workers=1) ile adil karşılaştırma; paralellik adım 19+ |
