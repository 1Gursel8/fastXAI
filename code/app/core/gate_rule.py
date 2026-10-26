"""K15 — Ağaç başına marj kapısı seçim kuralı (tek yer).

Kural: bir ağaçta, sunulan ön açıklamalardaki kritik tutarsızlığı hedefi AŞMAYAN EN BÜYÜK g.
benchmark/gate_selection.py (kapı seçimi) ve app/core/threshold_optimizer.py (adım 20, eşik başına kapının
yeniden seçimi) bu modülü kullanır; çalışan sistem benchmark paketine bağlı olmasın diye app/core/ altında (K20).
Sayılar adım 13'teki hâliyle aynı (4 haneye yuvarlanmış tutarsızlık hedefle karşılaştırılır).

Adım 22 (K27 #2, kullanıcı kararı) — güvenlik payı: `cache.margin_gate_rule`
  "point"        : nokta tahmini ≤ hedef (adım 13–21 kuralı; varsayılan, eski sonuçlar aynen üretilir)
  "wilson_upper" : kritik tutarsızlığın %(confidence) Wilson güven aralığının ÜST sınırı ≤ hedef. Pay, her ağacın
                   sunulan sayısına göre kendiliğinden ayarlanır (az örnekte geniş, çok örnekte dar).
"""
import math

import numpy as np

GATE_GRID = np.round(np.arange(0.20, 1.0001, 0.01), 2)
RULES = ("point", "wilson_upper")


def gate_curve(hit: np.ndarray, margin: np.ndarray, top1_ok: np.ndarray, grid=GATE_GRID) -> list[dict]:
    """g ızgarasında (served_rate, critical_discrepancy, n_served, n_wrong). margin: NaN → kapıdan geçmez."""
    margin = np.nan_to_num(margin, nan=np.inf)
    pts = []
    for g in grid:
        s = hit & (margin <= g)
        n_s = int(s.sum())
        n_w = int((s & ~top1_ok).sum())
        pts.append({"gate": float(g), "served_rate": round(float(s.mean()), 4) if len(s) else 0.0,
                    "critical_discrepancy": round(float(1 - top1_ok[s].mean()), 4) if s.any() else None,
                    "n_served": n_s, "n_wrong": n_w})
    return pts


def z_value(confidence: float) -> float:
    """İki yanlı güven aralığı için standart normal kantil (0,95 → 1,95996)."""
    from scipy.stats import norm
    return float(norm.ppf(1 - (1 - confidence) / 2))


def wilson_interval(n_wrong: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Oran için Wilson skor aralığı; n = 0 → (0, 1)."""
    if n <= 0:
        return 0.0, 1.0
    z = z_value(confidence)
    p = n_wrong / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def _n_wrong(p: dict) -> int:
    if "n_wrong" in p:
        return int(p["n_wrong"])
    return int(round((p["critical_discrepancy"] or 0.0) * p["n_served"]))


def gate_ok(p: dict, target: float, rule: str = "point", confidence: float = 0.95) -> bool:
    if p["critical_discrepancy"] is None:
        return False
    if rule == "point":
        return p["critical_discrepancy"] <= target
    if rule == "wilson_upper":
        return wilson_interval(_n_wrong(p), p["n_served"], confidence)[1] <= target
    raise ValueError(f"Bilinmeyen margin_gate_rule: {rule} (geçerli: {RULES})")


def select_gate(points: list[dict], target: float, rule: str = "point", confidence: float = 0.95) -> dict | None:
    """Kuralı sağlayan en büyük g'nin noktası; hiçbiri sağlamıyorsa None."""
    ok = [p for p in points if gate_ok(p, target, rule, confidence)]
    return max(ok, key=lambda p: p["gate"]) if ok else None


def rule_from_config(config) -> tuple[str, float]:
    """(kural, güven düzeyi) — config'te alan yoksa adım 13–21 kuralı (point)."""
    c = config.cache
    return getattr(c, "margin_gate_rule", "point"), float(getattr(c, "margin_gate_confidence", 0.95))
