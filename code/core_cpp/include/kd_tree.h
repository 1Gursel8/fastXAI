// Adım 18 — C++ KD-Tree arama çekirdeği (spec §3.1–§3.2, K13 motor sözleşmesi).
//
// Sözleşme (Python motorlarıyla BİREBİR aynı; app/core/kdtree_python.py):
//   nearest(query, threshold_squared, epsilon) -> (index, squared_distance); hit yoksa (-1, +inf).
//   - Kareli Öklid, karekök YOK.
//   - KANONİK mesafe: float32 koordinatlar double'a çevrilir, kareler sütun sırasıyla (k = 0..d-1)
//     ardışık toplanır. Derleme -ffp-contract=off ile yapılır: aksi hâlde derleyici
//     "s += diff * diff"yi tek bir FMA komutuna birleştirebilir ve sonuç son hanede değişir.
//   - Eşik DAHİL (<=). En iyi aday başlangıçta eşiğin kendisidir; eşikten uzak dallar gezilmez.
//   - Eşitlikte EN KÜÇÜK özgün indeks kazanır.
//   - Budama: plane_sq * (1+eps)^2 > best_sq ise dal atlanır (eşitlikte gezilir).
//
// Spec'ten bilinçli sapmalar (K13, K22):
//   - Spec nearest() için std::pair<int, float> ve float biriktirici gösteriyor; parite için double.
//   - Ağaç kurulumu saf Python motoruyla aynıdır: en geniş yayılımlı eksen (eşitlikte ilk eksen),
//     (değer, indeks) sırasıyla dizilip orta konumdan bölme; yayılım 0 ise yaprak.
//   - Noktalar kurulumda BİR KEZ yaprak sırasına göre bitişik bir float32 diziye kopyalanır (önbellek
//     dostu ardışık okuma, kullanıcı kararı K22). Sorgular kopyasız.
//   - Sanal fonksiyon yok; düğümler tek bir bitişik dizide, indeksle (örtük ağaç, spec §3.2).
//   - insert() (buffer tree, FAZ 2) yazılmadı.
#pragma once

#include <cstddef>
#include <cstdint>
#include <utility>
#include <vector>

namespace fastxai {

struct Node {
    int32_t dim;       // -1 → yaprak
    double split;      // bölme değeri (dim ekseninde)
    int32_t left;      // çocuk düğüm indeksleri (yaprakta -1)
    int32_t right;
    int64_t start;     // yaprak sırasındaki [start, end) aralığı
    int64_t end;
};

class KDTree {
public:
    // points: n x d satır-öncelikli float32 dizi (kopyalanır, çağıranın dizisi tutulmaz)
    KDTree(const float* points, std::size_t n, std::size_t d, std::size_t leaf_size);

    // Döner: {özgün indeks, kareli mesafe}; hit yoksa {-1, +inf}
    std::pair<int64_t, double> nearest(const float* query, double threshold_squared, double epsilon) const;

    // Q: n_q x d satır-öncelikli; sonuçlar out_idx / out_sq'ya yazılır
    void nearest_batch(const float* queries, std::size_t n_q, double threshold_squared, double epsilon,
                       int64_t* out_idx, double* out_sq) const;

    std::size_t size() const { return n_; }
    std::size_t dim() const { return d_; }
    std::size_t leaf_size() const { return leaf_size_; }
    std::size_t node_count() const { return nodes_.size(); }
    std::size_t max_depth() const { return max_depth_; }
    std::size_t memory_bytes() const;   // ağacın kendi belleği (düğümler + kopya noktalar + indeksler)

private:
    int32_t build(int64_t start, int64_t end, std::vector<int64_t>& order, const float* points, std::size_t depth);
    void search(int32_t node, const double* q, double eps_factor, int64_t& best_idx, double& best_sq) const;

    std::size_t n_, d_, leaf_size_, max_depth_ = 0;
    std::vector<Node> nodes_;
    std::vector<float> points_;      // yaprak sırasında kopya (n x d)
    std::vector<int64_t> index_;     // yaprak sırasındaki konum → özgün indeks
};

}  // namespace fastxai
