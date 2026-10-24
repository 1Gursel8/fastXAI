// Adım 20 — Golden-section eşik optimizasyonu (spec §2.2; kurulum anında, dış kütüphanesiz).
//
// Kayıp fonksiyonu Python'dan verilir (indeks kurma + val'de kapsam ölçümü; app/core/threshold_optimizer.py).
// Algoritma spec §2.2'dekiyle birebir aynı: altın oran sabiti, güncelleme kuralı ve sonuç = son aralığın orta
// noktası. Eşitlikte (fc == fd) spec'teki gibi "else" dalı çalışır (aralık üst uca doğru daralır).
//
// İz (trace): her kayıp değerlendirmesi sırasıyla kaydedilir (ızgara ile karşılaştırma ve tek-modluluk denetimi
// için, K19 §4). Python'daki yedek uygulama (C++ modülü yokken) aynı sırayı ve aynı sayıları üretir (parite testi).
#pragma once

#include <functional>
#include <vector>

namespace fastxai {

struct GoldenEvaluation {
    int eval_index;   // 0'dan başlayan değerlendirme sırası
    int iteration;    // 0 = başlangıçtaki iki değerlendirme; i ≥ 1 = i. iterasyonda eklenen nokta
    double x;         // denenen eşik
    double f;         // kayıp
    double a, b;      // değerlendirme anındaki arama aralığı
};

struct GoldenResult {
    double x;                               // sonuç: son aralığın orta noktası (spec §2.2)
    double a, b;                            // son aralık
    int n_iterations;
    bool converged;                         // (b - a) <= tol ile mi durdu (max_iter'e takılmadan)?
    std::vector<GoldenEvaluation> evaluations;
};

GoldenResult golden_section_search(const std::function<double(double)>& loss_fn, double lo, double hi, double tol,
                                   int max_iter);

}  // namespace fastxai
