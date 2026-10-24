// Adım 20 — Golden-section arama (spec §2.2). Ayrıntı: include/threshold_optimizer.h
#include "threshold_optimizer.h"

#include <stdexcept>

namespace fastxai {

GoldenResult golden_section_search(const std::function<double(double)>& loss_fn, double lo, double hi, double tol,
                                   int max_iter) {
    if (!(lo < hi)) throw std::invalid_argument("golden_section_search: lo < hi olmalı");
    if (!(tol > 0.0)) throw std::invalid_argument("golden_section_search: tol > 0 olmalı");
    if (max_iter < 0) throw std::invalid_argument("golden_section_search: max_iter >= 0 olmalı");

    const double GR = 0.6180339887498949;  // (sqrt(5)-1)/2, sabit olarak yazılır (spec)
    GoldenResult r;
    double a = lo, b = hi;
    auto eval = [&](double x, int iteration) {
        const double f = loss_fn(x);
        r.evaluations.push_back({static_cast<int>(r.evaluations.size()), iteration, x, f, a, b});
        return f;
    };
    double c = b - GR * (b - a);
    double d = a + GR * (b - a);
    double fc = eval(c, 0), fd = eval(d, 0);

    int i = 0;
    for (; i < max_iter && (b - a) > tol; ++i) {
        if (fc < fd) {
            b = d; d = c; fd = fc;
            c = b - GR * (b - a);
            fc = eval(c, i + 1);
        } else {
            a = c; c = d; fc = fd;
            d = a + GR * (b - a);
            fd = eval(d, i + 1);
        }
    }
    r.a = a;
    r.b = b;
    r.n_iterations = i;
    r.converged = (b - a) <= tol;
    r.x = (a + b) / 2.0;
    return r;
}

}  // namespace fastxai
