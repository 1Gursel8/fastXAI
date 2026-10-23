"""Adım 18 — C++ KD-Tree motorunun Python sarmalayıcısı (`cpp_custom`).

Diğer motorlarla aynı arayüz (KDTreeEngine, K13): nearest(query, threshold_squared, epsilon) ve
nearest_batch(Q, threshold_squared, epsilon). Hesabın tamamı C++'ta (core_cpp/); burada yalnızca diziler
float32 + bitişik yapılıp modüle verilir (spec §3.2: bağlamada kopya yok).

Modül derlenmemişse bu dosyanın içe aktarılması ImportError verir; make_engine("cpp_custom") o zaman
uyarıyla scipy'ye düşer (spec §3.3). Derleme: .venv/bin/python -m app.core.build_cpp
"""
import math

import numpy as np

from app.core import _kdtree_cpp
from app.core.kdtree_python import MISS, KDTreeEngine, _check_query


class CppKDTreeEngine(KDTreeEngine):
    name = "cpp_custom"

    def __init__(self, points, leaf_size: int = 32):
        super().__init__(points, leaf_size)
        self._tree = _kdtree_cpp.KDTree(self.points, self.leaf_size)

    def nearest(self, query, threshold_squared: float, epsilon: float = 0.0) -> tuple[int, float]:
        q = _check_query(query, self.d)              # float32, tek boyut, boyut denetimi
        idx, sq = self._tree.nearest(q, float(threshold_squared), float(epsilon))
        return (int(idx), float(sq)) if idx != -1 else MISS

    def nearest_batch(self, queries, threshold_squared: float, epsilon: float = 0.0):
        Q = np.ascontiguousarray(np.atleast_2d(np.asarray(queries, dtype=np.float32)))
        if Q.shape[1] != self.d:
            raise ValueError(f"Sorgu boyutu {Q.shape[1]}, ağaç boyutu {self.d}")
        return self._tree.nearest_batch(Q, float(threshold_squared), float(epsilon))

    # ölçüm için
    @property
    def memory_bytes(self) -> int:
        return int(self._tree.memory_bytes)

    @property
    def node_count(self) -> int:
        return int(self._tree.node_count)

    @property
    def max_depth(self) -> int:
        return int(self._tree.max_depth)


def build_info() -> dict:
    return {"compiler": _kdtree_cpp.compiler, "build_flags": _kdtree_cpp.build_flags}


assert MISS == (-1, math.inf)
