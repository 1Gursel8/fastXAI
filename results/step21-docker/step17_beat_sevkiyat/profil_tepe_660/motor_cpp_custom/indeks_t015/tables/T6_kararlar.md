<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Adım 17 kararları (ILERLEME.md → K21)**

| Soru | Karar (kullanıcı) | Gerekçe |
|---|---|---|
| Sevkiyat görevi nerede çalışsın? | Ayrı kuyruk (shap.dispatch) + modeli yüklemeyen hafif worker | Varsayılan kuyruk acil kuyruk: dolduğunda sevkiyat da beklerdi ve son tarihi geçenler sevk edilemezdi |
| Sevkiyat hızı ve geri basınç | Kuyruğu sınırlı doldur: 5 sn'de bir; acil ≤ 20 ise doğrulama kuyruğunda ≤ 2 toplu iş bekleyecek kadar parti | Spec (60 sn'de 1 parti) ~8 doğrulama/sn tavanı demek; sınırsız sevk ise broker'da yığılma ve son tarih denetiminin kaybı |
| Son tarihi geçenler | 500'lük parçalar, hepsi o turda, geri basınçtan bağımsız | Tek görevde binlerce kayıt yüzlerce MB'lık mesaj olurdu |
| Acil hattın etkilenmediği nasıl sınanır? | Test deterministik (yönlendirme, kuyruklar, geri basınç); gecikme farkı ölçümde raporlanır | Bu makinede CPU ortak ve gecikme gürültülü; p95 eşikli test ara sıra kalırdı |
| İlk ölçüm soruyu yanıtlayamadı: yeniden nasıl ölçülsün? | Yeni tasarım (tepe 600/sn × 15 sn, son tarih 60 sn, arka plan denetimi); ilk ölçüm 'aşırı yük senaryosu' eki | Aşırı yükte geri basınç sürekli açık, doğrulamaların %81'i son tarihe takıldı; dış yük koşumlar arasında farklıydı. İlk veri son tarih güvencesini gösteriyor |

* · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: profil_tepe_660/motor_cpp_custom/indeks_t015*
