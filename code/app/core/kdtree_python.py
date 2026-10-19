"""Adım 10 — KD-Tree arama motorları (Python tarafı).

Spec §3.1'deki C++ arayüzünün Python karşılıkları; adım 19'daki üç yönlü motor karşılaştırmasının
(saf Python / scipy / C++) Python ayakları. Hepsi AYNI sözleşmeyi uygular:

    engine.nearest(query, threshold_squared, epsilon) -> (index, squared_distance)

Sözleşme:
- Mesafe: kareli Öklid (karekök YOK, spec §3.2). KANONİK HESAP: float32 koordinatlar float64'e
  çevrilir ve kareler sütun sırasıyla (k = 0, 1, …, d−1) TEK TEK toplanır. Motorlar arası parite
  için bu sıra önemlidir: numpy'nin ikili (pairwise) toplaması son hanede farklı sonuç verebilir.
  C++ motoru (adım 18) da aynı sırayla double biriktirmelidir.
- Eşik DAHİL: squared_distance <= threshold_squared ise hit. Hit yoksa (-1, inf).
- Eşitlik kuralı: aynı mesafedeki adaylardan EN KÜÇÜK indeks kazanır (motorlar arası parite için;
  X_index'te değer yığılmaları nedeniyle eşit mesafe sık görülür — adım 8).
- epsilon (spec: ε-yaklaşık arama): dönen nokta, gerçek en yakın komşunun en fazla (1+ε) katı
  uzaklıkta olabilir. ε = 0 → kesin arama (VARSAYILAN, yasal uyumluluk). Budama koşulu spec §3.2:
  plane_dist_squared * (1+ε)² > best_dist_squared → dal atlanır.
- Eşik aramanın parçasıdır: en iyi aday başlangıçta eşiğin kendisidir, eşikten uzak dallar aranmaz.

Motorlar:
- PurePythonKDTree: saf Python (döngüler Python'da), dizi tabanlı örtük ağaç. Ölçüm referansı.
- ScipyKDTree: scipy.spatial.cKDTree sarmalayıcısı (C ile yazılmış, olgun kütüphane).
- BruteForceEngine: numpy ile tüm noktaları tarar. Doğruluk ORACLE'ı (testler) ve küçük kümeler için.
"""
import logging
import math
import os

import numpy as np

log = logging.getLogger(__name__)

MISS = (-1, math.inf)


def squared_distances(points64: np.ndarray, q64: np.ndarray) -> np.ndarray:
    """Kanonik kareli mesafe: sütun sırasıyla ardışık float64 toplam (satırlar vektörize)."""
    s = np.zeros(points64.shape[0], dtype=np.float64)
    for k in range(points64.shape[1]):
        diff = points64[:, k] - q64[k]
        s += diff * diff
    return s


def _as_points(points) -> np.ndarray:
    pts = np.ascontiguousarray(points, dtype=np.float32)
    if pts.ndim != 2:
        raise ValueError(f"points (n, d) olmalı, gelen şekil {pts.shape}")
    return pts


def _check_query(query, d: int) -> np.ndarray:
    q = np.asarray(query, dtype=np.float32).reshape(-1)
    if q.shape[0] != d:
        raise ValueError(f"Sorgu boyutu {q.shape[0]}, ağaç boyutu {d}")
    return q


class KDTreeEngine:
    """Ortak arayüz. Alt sınıflar nearest()'i uygular."""
    name = "base"

    def __init__(self, points, leaf_size: int = 32):
        self.points = _as_points(points)
        self.n, self.d = self.points.shape
        self.leaf_size = int(leaf_size)

    def size(self) -> int:
        return self.n

    def nearest(self, query, threshold_squared: float, epsilon: float = 0.0) -> tuple[int, float]:
        raise NotImplementedError

    def nearest_batch(self, queries, threshold_squared: float, epsilon: float = 0.0):
        """(n_q,) indeks ve (n_q,) kareli mesafe dizileri. Varsayılan: tek tek sorgu."""
        Q = np.asarray(queries, dtype=np.float32)
        idx = np.empty(len(Q), dtype=np.int64)
        dist = np.empty(len(Q), dtype=np.float64)
        for i, q in enumerate(Q):
            idx[i], dist[i] = self.nearest(q, threshold_squared, epsilon)
        return idx, dist


# --------------------------------------------------------------------------- saf Python
class PurePythonKDTree(KDTreeEngine):
    """Saf Python KD-Tree. Düğümler bağımsız nesneler değil, paralel listelerde tutulur
    (spec §3.2'deki dizi tabanlı örtük ağaç fikrinin Python karşılığı).

    Bölme: en geniş yayılımlı eksen, medyan pozisyondan. Sol = [start, mid), sağ = [mid, end);
    sıralı olduğu için sol koordinatlar ≤ split_val ≤ sağ koordinatlar.
    """
    name = "python_pure"

    def __init__(self, points, leaf_size: int = 32):
        super().__init__(points, leaf_size)
        self._pts = self.points.astype(np.float64).tolist()      # Python float listeleri
        self._order = list(range(self.n))
        # düğüm dizileri
        self._dim, self._val, self._left, self._right, self._start, self._end = [], [], [], [], [], []
        if self.n:
            self._build(0, self.n)

    def _new_node(self, start, end) -> int:
        for arr, v in ((self._dim, -1), (self._val, 0.0), (self._left, -1), (self._right, -1),
                       (self._start, start), (self._end, end)):
            arr.append(v)
        return len(self._dim) - 1

    def _build(self, start: int, end: int) -> int:
        node = self._new_node(start, end)
        if end - start <= self.leaf_size:
            return node
        idx = self._order[start:end]
        best_dim, best_spread = 0, -1.0
        for k in range(self.d):
            vals = [self._pts[i][k] for i in idx]
            spread = max(vals) - min(vals)
            if spread > best_spread:
                best_dim, best_spread = k, spread
        if best_spread <= 0.0:                     # tüm noktalar aynı → yaprak
            return node
        idx.sort(key=lambda i: (self._pts[i][best_dim], i))
        self._order[start:end] = idx
        mid = (start + end) // 2
        self._dim[node] = best_dim
        self._val[node] = self._pts[idx[mid - start]][best_dim]
        self._left[node] = self._build(start, mid)
        self._right[node] = self._build(mid, end)
        return node

    def nearest(self, query, threshold_squared: float, epsilon: float = 0.0) -> tuple[int, float]:
        if self.n == 0:
            return MISS
        q = _check_query(query, self.d).astype(np.float64).tolist()
        self._best_idx, self._best_sq = -1, float(threshold_squared)
        self._eps_factor = (1.0 + epsilon) ** 2
        self._search(0, q)
        return (self._best_idx, self._best_sq) if self._best_idx != -1 else MISS

    def _search(self, node: int, q: list) -> None:
        dim = self._dim[node]
        if dim == -1:                              # yaprak: doğrusal tarama
            pts, order = self._pts, self._order
            for pos in range(self._start[node], self._end[node]):
                i = order[pos]
                p = pts[i]
                s = 0.0
                for k in range(self.d):
                    diff = q[k] - p[k]
                    s += diff * diff
                if s < self._best_sq or (s == self._best_sq and (self._best_idx == -1 or i < self._best_idx)):
                    self._best_idx, self._best_sq = i, s
            return
        diff = q[dim] - self._val[node]
        near, far = (self._left[node], self._right[node]) if diff < 0 else (self._right[node], self._left[node])
        self._search(near, q)
        # spec §3.2 budama koşulu (ε dahil); eşitlikte dal gezilir (eşitlik kuralı için)
        if diff * diff * self._eps_factor <= self._best_sq:
            self._search(far, q)


# --------------------------------------------------------------------------- scipy
class ScipyKDTree(KDTreeEngine):
    """scipy.spatial.cKDTree sarmalayıcısı. scipy'nin eps tanımı spec'inkiyle aynıdır
    ((1+ε) × gerçek en yakın mesafe). Eşitlik kuralı için en yakın k aday alınıp en küçük
    indeksli olan seçilir."""
    name = "scipy"
    TIE_K = 8

    def __init__(self, points, leaf_size: int = 32):
        super().__init__(points, leaf_size)
        from scipy.spatial import cKDTree
        self._tree = cKDTree(self.points.astype(np.float64), leafsize=self.leaf_size) if self.n else None

    def nearest_batch(self, queries, threshold_squared: float, epsilon: float = 0.0):
        Q = np.atleast_2d(np.asarray(queries, dtype=np.float32))
        if Q.shape[1] != self.d:
            raise ValueError(f"Sorgu boyutu {Q.shape[1]}, ağaç boyutu {self.d}")
        if self.n == 0:
            return np.full(len(Q), -1, np.int64), np.full(len(Q), np.inf)
        bound = np.nextafter(math.sqrt(threshold_squared), np.inf)    # eşik dahil
        k = min(self.TIE_K, self.n)
        dist, idx = self._tree.query(Q.astype(np.float64), k=k, eps=epsilon, distance_upper_bound=bound)
        dist, idx = np.atleast_2d(dist).reshape(len(Q), k), np.atleast_2d(idx).reshape(len(Q), k)
        out_idx = np.full(len(Q), -1, np.int64)
        out_sq = np.full(len(Q), np.inf)
        for r in range(len(Q)):
            valid = np.isfinite(dist[r])
            if not valid.any():
                continue
            cand = idx[r][valid]
            q64 = Q[r].astype(np.float64)
            # adayların kareli mesafesi diğer motorlarla aynı KANONİK biçimde yeniden hesaplanır
            sq = squared_distances(self.points[cand].astype(np.float64), q64)
            ok = sq <= threshold_squared
            if not ok.any():
                continue
            cand, sq = cand[ok], sq[ok]
            m = sq.min()
            if valid.sum() == k and (sq == m).sum() == len(sq):
                # eşitlik doygunluğu: k adayın hepsi aynı mesafede → o mesafedeki TÜM noktalar
                ball = np.array(self._tree.query_ball_point(q64, np.nextafter(math.sqrt(m), np.inf),
                                                            eps=0.0), dtype=np.int64)
                bsq = squared_distances(self.points[ball].astype(np.float64), q64)
                cand, sq = ball[bsq == m], bsq[bsq == m]
            winner = int(cand[sq == m].min())                         # eşitlik kuralı
            out_idx[r], out_sq[r] = winner, float(m)
        return out_idx, out_sq

    def nearest(self, query, threshold_squared: float, epsilon: float = 0.0) -> tuple[int, float]:
        q = _check_query(query, self.d)
        idx, sq = self.nearest_batch(q[None, :], threshold_squared, epsilon)
        return (int(idx[0]), float(sq[0])) if idx[0] != -1 else MISS


# --------------------------------------------------------------------------- kaba kuvvet
class BruteForceEngine(KDTreeEngine):
    """Tüm noktaları tarar (numpy). Kesin sonucu tanım gereği verir → testlerde oracle.
    epsilon yok sayılır (her zaman kesin)."""
    name = "brute_force"

    def __init__(self, points, leaf_size: int = 32):
        super().__init__(points, leaf_size)
        self._pts64 = self.points.astype(np.float64)

    def nearest(self, query, threshold_squared: float, epsilon: float = 0.0) -> tuple[int, float]:
        if self.n == 0:
            return MISS
        q = _check_query(query, self.d).astype(np.float64)
        sq = squared_distances(self._pts64, q)
        m = sq.min()
        if m > threshold_squared:
            return MISS
        return int(np.flatnonzero(sq == m)[0]), float(m)


ENGINES = {"python_pure": PurePythonKDTree, "scipy": ScipyKDTree, "brute_force": BruteForceEngine}


def make_engine(name: str, points, leaf_size: int = 32) -> KDTreeEngine:
    """Motor fabrikası. 'cpp_custom' istenip C++ modülü yoksa ya da FASTXAI_USE_CPP=0 ise
    scipy'ye düşülür (spec §3.3: C++ derlemesi tıkansa da proje durmaz)."""
    if name == "cpp_custom":
        if os.environ.get("FASTXAI_USE_CPP", "1") != "0":
            try:
                from app.core.kdtree_cpp import CppKDTreeEngine      # adım 18
                return CppKDTreeEngine(points, leaf_size)
            except ImportError:
                log.warning("C++ KD-Tree modülü bulunamadı; scipy motoruna düşülüyor")
        name = "scipy"
    if name not in ENGINES:
        raise ValueError(f"Bilinmeyen motor: {name}")
    return ENGINES[name](points, leaf_size)
