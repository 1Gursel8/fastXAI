// Adım 18 — C++ KD-Tree arama çekirdeği. Sözleşme ve sapmalar: include/kd_tree.h.
// Mantık saf Python motoruyla (PurePythonKDTree) satır satır aynıdır; parite buna dayanır.
#include "kd_tree.h"

#include <algorithm>
#include <limits>

namespace fastxai {

KDTree::KDTree(const float* points, std::size_t n, std::size_t d, std::size_t leaf_size)
    : n_(n), d_(d), leaf_size_(leaf_size) {
    std::vector<int64_t> order(n);
    for (std::size_t i = 0; i < n; ++i) order[i] = static_cast<int64_t>(i);
    if (n) {
        nodes_.reserve(2 * (n / std::max<std::size_t>(leaf_size, 1) + 1));
        build(0, static_cast<int64_t>(n), order, points, 1);
    }
    // noktalar yaprak sırasına göre bitişik diziye (bir kez); yaprak taraması ardışık bellek okur
    points_.resize(n * d);
    for (std::size_t pos = 0; pos < n; ++pos) {
        const float* src = points + static_cast<std::size_t>(order[pos]) * d;
        std::copy(src, src + d, points_.begin() + pos * d);
    }
    index_ = std::move(order);
}

int32_t KDTree::build(int64_t start, int64_t end, std::vector<int64_t>& order, const float* points,
                      std::size_t depth) {
    max_depth_ = std::max(max_depth_, depth);
    const int32_t node = static_cast<int32_t>(nodes_.size());
    nodes_.push_back(Node{-1, 0.0, -1, -1, start, end});
    if (end - start <= static_cast<int64_t>(leaf_size_)) return node;

    // en geniş yayılımlı eksen (double; eşitlikte ilk eksen — Python'daki "spread > best_spread")
    int32_t best_dim = 0;
    double best_spread = -1.0;
    for (std::size_t k = 0; k < d_; ++k) {
        double lo = std::numeric_limits<double>::infinity(), hi = -lo;
        for (int64_t pos = start; pos < end; ++pos) {
            const double v = static_cast<double>(points[static_cast<std::size_t>(order[pos]) * d_ + k]);
            lo = std::min(lo, v);
            hi = std::max(hi, v);
        }
        const double spread = hi - lo;
        if (spread > best_spread) {
            best_dim = static_cast<int32_t>(k);
            best_spread = spread;
        }
    }
    if (best_spread <= 0.0) return node;   // bütün noktalar aynı → yaprak

    // (değer, özgün indeks) sırası: anahtar benzersiz → std::sort deterministik, Python'la aynı sıra
    const std::size_t bd = static_cast<std::size_t>(best_dim);
    std::sort(order.begin() + start, order.begin() + end, [&](int64_t a, int64_t b) {
        const float va = points[static_cast<std::size_t>(a) * d_ + bd];
        const float vb = points[static_cast<std::size_t>(b) * d_ + bd];
        return va < vb || (va == vb && a < b);
    });
    const int64_t mid = (start + end) / 2;
    const double split = static_cast<double>(points[static_cast<std::size_t>(order[mid]) * d_ + bd]);
    const int32_t left = build(start, mid, order, points, depth + 1);
    const int32_t right = build(mid, end, order, points, depth + 1);
    nodes_[node].dim = best_dim;
    nodes_[node].split = split;
    nodes_[node].left = left;
    nodes_[node].right = right;
    return node;
}

void KDTree::search(int32_t node, const double* q, double eps_factor, int64_t& best_idx, double& best_sq) const {
    const Node& nd = nodes_[static_cast<std::size_t>(node)];
    if (nd.dim == -1) {                                    // yaprak: doğrusal tarama
        for (int64_t pos = nd.start; pos < nd.end; ++pos) {
            const float* p = points_.data() + static_cast<std::size_t>(pos) * d_;
            double s = 0.0;
            for (std::size_t k = 0; k < d_; ++k) {         // kanonik ardışık toplam (K13)
                const double diff = q[k] - static_cast<double>(p[k]);
                s += diff * diff;
            }
            const int64_t i = index_[static_cast<std::size_t>(pos)];
            if (s < best_sq || (s == best_sq && (best_idx == -1 || i < best_idx))) {
                best_idx = i;
                best_sq = s;
            }
        }
        return;
    }
    const double diff = q[nd.dim] - nd.split;
    const int32_t near_child = diff < 0 ? nd.left : nd.right;
    const int32_t far_child = diff < 0 ? nd.right : nd.left;
    search(near_child, q, eps_factor, best_idx, best_sq);
    if (diff * diff * eps_factor <= best_sq)              // spec §3.2 budama; eşitlikte dal gezilir
        search(far_child, q, eps_factor, best_idx, best_sq);
}

std::pair<int64_t, double> KDTree::nearest(const float* query, double threshold_squared, double epsilon) const {
    const double inf = std::numeric_limits<double>::infinity();
    if (n_ == 0) return {-1, inf};
    // sorgu double'a bir kez çevrilir; d ≤ 64 ise yığında (sorgu başına bellek ayırma yok)
    double stack_q[64];
    std::vector<double> heap_q;
    double* q = stack_q;
    if (d_ > 64) {
        heap_q.resize(d_);
        q = heap_q.data();
    }
    for (std::size_t k = 0; k < d_; ++k) q[k] = static_cast<double>(query[k]);
    int64_t best_idx = -1;
    double best_sq = threshold_squared;                    // eşik aramanın parçası
    const double eps_factor = (1.0 + epsilon) * (1.0 + epsilon);
    search(0, q, eps_factor, best_idx, best_sq);
    if (best_idx == -1) return {-1, inf};
    return {best_idx, best_sq};
}

void KDTree::nearest_batch(const float* queries, std::size_t n_q, double threshold_squared, double epsilon,
                           int64_t* out_idx, double* out_sq) const {
    for (std::size_t r = 0; r < n_q; ++r) {
        const auto res = nearest(queries + r * d_, threshold_squared, epsilon);
        out_idx[r] = res.first;
        out_sq[r] = res.second;
    }
}

std::size_t KDTree::memory_bytes() const {
    return nodes_.capacity() * sizeof(Node) + points_.capacity() * sizeof(float) +
           index_.capacity() * sizeof(int64_t) + sizeof(*this);
}

}  // namespace fastxai
