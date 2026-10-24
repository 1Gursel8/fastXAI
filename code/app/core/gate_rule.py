"""K15 — Ağaç başına marj kapısı seçim kuralı (tek yer).

Kural: bir ağaçta, sunulan ön açıklamalardaki kritik tutarsızlığı hedefi AŞMAYAN EN BÜYÜK g.
benchmark/gate_selection.py (kapı seçimi) ve app/core/threshold_optimizer.py (adım 20, eşik başına kapının
yeniden seçimi) bu modülü kullanır; çalışan sistem benchmark paketine bağlı olmasın diye app/core/ altında (K20).
Sayılar adım 13'teki hâliyle aynı (4 haneye yuvarlanmış tutarsızlık hedefle karşılaştırılır).
"""
import numpy as np

GATE_GRID = np.round(np.arange(0.20, 1.0001, 0.01), 2)


def gate_curve(hit: np.ndarray, margin: np.ndarray, top1_ok: np.ndarray, grid=GATE_GRID) -> list[dict]:
    """g ızgarasında (served_rate, critical_discrepancy, n_served). margin: NaN → kapıdan geçmez."""
    margin = np.nan_to_num(margin, nan=np.inf)
    pts = []
    for g in grid:
        s = hit & (margin <= g)
        pts.append({"gate": float(g), "served_rate": round(float(s.mean()), 4) if len(s) else 0.0,
                    "critical_discrepancy": round(float(1 - top1_ok[s].mean()), 4) if s.any() else None,
                    "n_served": int(s.sum())})
    return pts


def select_gate(points: list[dict], target: float) -> dict | None:
    """Kritik tutarsızlığı hedefi aşmayan en büyük g'nin noktası; hiçbiri sağlamıyorsa None."""
    ok = [p for p in points if p["critical_discrepancy"] is not None and p["critical_discrepancy"] <= target]
    return max(ok, key=lambda p: p["gate"]) if ok else None
