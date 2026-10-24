"""Adım 11 — Karar bazlı çift ağaç yönlendirmesi (spec §3.4) ve statik indeksin kaydı/yüklenmesi.

DualTreeRouter, XGBoost kararına göre accept_tree ya da reject_tree'de en yakın centroid'i arar ve
açıklama-marjı kapısını (K12) uygular. TreeSHAP'a HİÇ erişimi yoktur: hit yolunda açıklama
yalnızca önceden hesaplanmış centroid_shap'tan gelir (spec §0, K8).

Sonuç alanları:
- is_hit    : eşik içinde centroid bulundu
- is_served : hit VE (kapı kapalı ya da centroid_margin ≤ margin_gate) → ön açıklama sunulur
- is_hit ama not is_served → istek miss gibi işlenir (stage "pending", acil kuyruk)
"""
import json
from dataclasses import dataclass

import numpy as np

from app.config import Config
from app.core.kdtree_python import make_engine

ACCEPT, REJECT = "accept", "reject"
TREE_KINDS = (ACCEPT, REJECT)


@dataclass
class CacheResult:
    tree_kind: str
    is_hit: bool
    is_served: bool
    centroid_id: int                  # -1 → miss
    squared_distance: float
    centroid_margin: float | None
    shap: np.ndarray | None           # yalnızca is_served iken dolu (shap_approx)


@dataclass
class TreeIndex:
    """Tek bir ağacın statik içeriği (kurulumda bir kez hesaplanır, çalışma anında değişmez)."""
    kind: str
    centroids: np.ndarray             # (C, d) float32 — X_index uzayı
    centroid_shap: np.ndarray         # (C, n_features) float32 — log-odds
    centroid_margin: np.ndarray       # (C,) float64
    n_members: np.ndarray             # (C,) int64


class DualTreeRouter:
    def __init__(self, accept: TreeIndex, reject: TreeIndex, config: Config, d: int):
        self.config, self.d = config, d
        self.index = {ACCEPT: accept, REJECT: reject}
        leaf = config.kdtree.leaf_size
        self.trees = {k: make_engine(config.engine.selected, self.index[k].centroids, leaf)
                      for k in TREE_KINDS}
        self.threshold_squared = {k: config.threshold_squared(k, d) for k in TREE_KINDS}

    @staticmethod
    def tree_kind_for(decision: str) -> str:
        if decision == "ACCEPTED":
            return ACCEPT
        if decision == "REJECTED":
            return REJECT
        raise ValueError(f"Geçersiz karar: {decision}")

    def gate_for(self, kind: str) -> float:
        """K15 — dual_gate açıksa ağaca özgü kapı, değilse ortak kapı (dual_threshold ile aynı desen)."""
        c = self.config.cache
        if not c.margin_gate_enabled:
            return np.inf
        return getattr(c, f"margin_gate_{kind}") if c.dual_gate else c.margin_gate

    def _gate(self, kind: str, margin: float) -> bool:
        return margin <= self.gate_for(kind)

    def query(self, decision: str, vec: np.ndarray) -> CacheResult:
        kind = self.tree_kind_for(decision)
        idx, dist_sq = self.trees[kind].nearest(vec, self.threshold_squared[kind], self.config.kdtree.epsilon)
        if idx == -1:
            return CacheResult(kind, False, False, -1, dist_sq, None, None)
        tree = self.index[kind]
        margin = float(tree.centroid_margin[idx])
        served = self._gate(kind, margin)
        return CacheResult(kind, True, served, int(idx), float(dist_sq), margin,
                           tree.centroid_shap[idx] if served else None)

    def query_batch(self, decisions: np.ndarray, X_index: np.ndarray) -> dict:
        """Çevrimdışı ölçüm için toplu sorgu: her satır kendi kararının ağacına gider."""
        n = len(X_index)
        out = {"tree_kind": np.empty(n, dtype=object), "centroid_id": np.full(n, -1, np.int64),
               "squared_distance": np.full(n, np.inf), "is_hit": np.zeros(n, bool),
               "is_served": np.zeros(n, bool), "centroid_margin": np.full(n, np.nan)}
        for kind in TREE_KINDS:
            rows = np.flatnonzero(decisions == ("REJECTED" if kind == REJECT else "ACCEPTED"))
            out["tree_kind"][rows] = kind
            if not len(rows):
                continue
            idx, sq = self.trees[kind].nearest_batch(X_index[rows], self.threshold_squared[kind],
                                                     self.config.kdtree.epsilon)
            hit = idx != -1
            out["centroid_id"][rows], out["squared_distance"][rows], out["is_hit"][rows] = idx, sq, hit
            m = np.full(len(rows), np.nan)
            m[hit] = self.index[kind].centroid_margin[idx[hit]]
            out["centroid_margin"][rows] = m
            out["is_served"][rows] = hit & (np.nan_to_num(m, nan=np.inf) <= self.gate_for(kind))
        return out


# --------------------------------------------------------------------------- kalıcılık
def index_dir(config: Config):
    return config.path("artifacts_dir") / "index"


def save_index(config: Config, trees: dict[str, TreeIndex], meta: dict) -> None:
    out = index_dir(config)
    out.mkdir(parents=True, exist_ok=True)
    for kind, t in trees.items():
        np.savez_compressed(out / f"{kind}_tree.npz", centroids=t.centroids, centroid_shap=t.centroid_shap,
                            centroid_margin=t.centroid_margin, n_members=t.n_members)
    (out / "index_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def load_index(config: Config, model_version: str) -> tuple[dict[str, TreeIndex], dict]:
    out = index_dir(config)
    meta = json.loads((out / "index_meta.json").read_text(encoding="utf-8"))
    if meta["model_version"] != model_version:
        raise ValueError(f"İndeks model {meta['model_version']} için kurulmuş, yüklü model {model_version}. "
                         "Adım 11'i yeniden çalıştırın (cache invalidation, spec §8).")
    trees = {}
    for kind in TREE_KINDS:
        z = np.load(out / f"{kind}_tree.npz")
        trees[kind] = TreeIndex(kind, z["centroids"], z["centroid_shap"], z["centroid_margin"], z["n_members"])
    return trees, meta


def load_router(config: Config, model_version: str) -> DualTreeRouter:
    trees, meta = load_index(config, model_version)
    if meta.get("dynamic_threshold"):
        # adım 20: indeks dynamic_threshold ile kurulduysa eşik ve kapı kurulumda seçildi → config'e bellekte işlenir
        from app.core.threshold_optimizer import apply_selection
        apply_selection(config, meta["dynamic_threshold"]["selection"])
    return DualTreeRouter(trees[ACCEPT], trees[REJECT], config, meta["d"])
