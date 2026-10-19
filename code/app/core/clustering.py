"""Adım 11 — Sıralı kümeleme (Sequential Clustering) ve centroid'lerin model uzayı karşılığı.

Algoritma (proje önerisi; spec §2 clustering):
  Noktalar SABİT sırayla (fixed_order: veri sırası) işlenir. Her nokta, X_index uzayında en yakın
  mevcut centroid'e kareli eşik dahilindeyse o kümeye katılır ve centroid'in konumu (ortalama)
  güncellenir; değilse yeni bir centroid olur. Kümeleme eşiği = sorgu eşiği (K7).

Uygulama ayrıntıları:
- Bölme (partition) hızlandırması: Bir nokta yalnızca KENDİ katı bölmesindeki (aynı eksiklik deseni
  + aynı ikili değerler) centroid'lerle karşılaştırılır. Farklı bölmedeki bir centroid'e mesafe
  ≥ 1 > eşik olduğundan (K9, K11) zaten katılamaz; sonuç değişmez, maliyet düşer.
- Bu yüzden her küme bölme bakımından SAFtır: centroid'in eksik sütunları tam −1, ikili sütunları
  tam 0/1 kalır.
- Mesafe kanonik (K13: ardışık float64). Eşitlikte en küçük centroid indeksi.
- centroid_model_space (K7): küme bittikten sonra üyelerin ham X_model değerleri sütun sütun
  ortalanır; bir sütun üyelerin > centroid_nan_majority (%50) kadarında NaN ise centroid'de NaN.
"""
import numpy as np


def partition_ids(X_index: np.ndarray, binary_mask: np.ndarray, sentinel: float) -> np.ndarray:
    """Her satır için katı bölme kimliği: (eksik mi? her sütun) + (ikili sütunların değeri)."""
    missing = X_index == sentinel
    binary_vals = np.where(binary_mask[None, :], X_index, 0.0) == 1.0
    key = np.concatenate([missing, binary_vals & binary_mask[None, :]], axis=1)
    _, ids = np.unique(np.packbits(key, axis=1), axis=0, return_inverse=True)
    return ids.reshape(-1)


class _Partition:
    """Bir bölmenin büyüyen centroid dizisi (kapasite ikiye katlanarak)."""
    __slots__ = ("ids", "coords", "counts", "size")

    def __init__(self, d: int, cap: int = 16):
        self.ids = np.empty(cap, dtype=np.int64)
        self.coords = np.empty((cap, d), dtype=np.float64)
        self.counts = np.empty(cap, dtype=np.int64)
        self.size = 0

    def append(self, gid: int, x: np.ndarray) -> None:
        if self.size == len(self.ids):
            cap = 2 * len(self.ids)
            for name in ("ids", "counts"):
                arr = getattr(self, name)
                new = np.empty(cap, dtype=arr.dtype)
                new[: self.size] = arr[: self.size]
                setattr(self, name, new)
            new = np.empty((cap, self.coords.shape[1]), dtype=np.float64)
            new[: self.size] = self.coords[: self.size]
            self.coords = new
        self.ids[self.size], self.coords[self.size], self.counts[self.size] = gid, x, 1
        self.size += 1


def sequential_clustering(X_index: np.ndarray, threshold_squared: float,
                          binary_mask: np.ndarray, sentinel: float):
    """Döner: (centroids (C, d) float32, labels (n,) int64 — her noktanın centroid'i,
    n_members (C,) int64, partition_of_centroid (C,) int64)."""
    X = np.asarray(X_index, dtype=np.float64)
    n, d = X.shape
    pids = partition_ids(X_index, binary_mask, sentinel)
    parts: dict[int, _Partition] = {}
    labels = np.empty(n, dtype=np.int64)
    centroid_part, centroid_pos = [], []          # global id → (bölme, bölme içi konum)

    for i in range(n):
        x = X[i]
        p = parts.get(pids[i])
        if p is None:
            p = parts[pids[i]] = _Partition(d)
        joined = False
        if p.size:
            C = p.coords[: p.size]
            s = np.zeros(p.size)
            for k in range(d):                    # kanonik ardışık toplam (K13)
                diff = C[:, k] - x[k]
                s += diff * diff
            j = int(np.argmin(s))                 # eşitlikte ilk = en küçük global id
            if s[j] <= threshold_squared:
                cnt = p.counts[j] + 1
                p.coords[j] += (x - p.coords[j]) / cnt      # koşan ortalama
                p.counts[j] = cnt
                labels[i] = p.ids[j]
                joined = True
        if not joined:
            gid = len(centroid_part)
            p.append(gid, x)
            centroid_part.append(pids[i])
            centroid_pos.append(p.size - 1)
            labels[i] = gid

    C_total = len(centroid_part)
    centroids = np.empty((C_total, d), dtype=np.float32)
    n_members = np.empty(C_total, dtype=np.int64)
    for gid, (pid, pos) in enumerate(zip(centroid_part, centroid_pos)):
        centroids[gid] = parts[pid].coords[pos]
        n_members[gid] = parts[pid].counts[pos]
    return centroids, labels, n_members, np.asarray(centroid_part, dtype=np.int64)


def aggregate_model_space(X_model: np.ndarray, labels: np.ndarray, n_centroids: int,
                          nan_majority: float) -> np.ndarray:
    """K7: üyelerin ham değerlerinin sütun bazında ortalaması; NaN payı > nan_majority → NaN."""
    X = np.asarray(X_model, dtype=np.float64)
    out = np.empty((n_centroids, X.shape[1]), dtype=np.float32)
    total = np.bincount(labels, minlength=n_centroids).astype(np.float64)
    for k in range(X.shape[1]):
        col = X[:, k]
        present = ~np.isnan(col)
        cnt = np.bincount(labels[present], minlength=n_centroids).astype(np.float64)
        sums = np.bincount(labels[present], weights=col[present], minlength=n_centroids)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = sums / cnt
        nan_share = 1.0 - cnt / total
        out[:, k] = np.where((nan_share > nan_majority) | (cnt == 0), np.nan, mean)
    return out


def member_drift(X_index: np.ndarray, labels: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    """Her üyenin SON centroid'ine kareli mesafesi (centroid'ler kümeleme sırasında kayar)."""
    diff = X_index.astype(np.float64) - centroids[labels].astype(np.float64)
    return (diff ** 2).sum(axis=1)
