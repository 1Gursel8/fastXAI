<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Ölçüm protokolü: geçerlilik (adım 17 + adım 21 ölçütleri)**

| Grup | Deneme | Geçerli | Geçersiz (tekrarlandı) | VM dışı CPU ort. % | VM dışı CPU en çok % | Tepe istemci gecikmesi en çok ms | TreeSHAP kayması en çok | HTTP hatası |
|---|---|---|---|---|---|---|---|---|
| aof | 6 | 6 | 0 | 2,4 | 3,4 | 0,96 | %1,2 | 175 |
| geri_basinc | 24 | 24 | 0 | 2,4 | 9,9 | 0,96 | %2,6 | 724 |
| kapali_dongu | 95 | 90 | 5 | 6,2 | 34,0 | — | %44,9 | 0 |
| tepe_profili | 18 | 18 | 0 | 3,2 | 9,9 | 1,28 | %2,8 | 259 |
| tepe_profili_api4 | 12 | 12 | 0 | 2,2 | 3,9 | 1,08 | %0,9 | 162 |
| worker_havuzu | 6 | 6 | 0 | 2,3 | 3,0 | — | %0,7 | 0 |

*geçerlilik: VM dışı CPU ort. ≤ %18, örnek boşluğu ≤ 3 sn, açık döngüde tepe istemci gecikmesi ≤ 10 ms, TreeSHAP ilk geçerli koşuma göre ≤ %5 yavaş; geçersiz koşum bir kez tekrarlanır · HTTP hatası: hepsi istemci tarafında bağlantı hatası (http = −1; boşta kapanmış keep-alive bağlantısının yeniden kullanımı, D11), isteklerin %0,03–0,4'ü, gecikme istatistiklerine girmez*
