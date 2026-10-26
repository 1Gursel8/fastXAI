"""Adım 20 — Golden-section ile benzerlik eşiğinin seçimi (spec §2.2; kurulum anında, çalışma anında DEĞİL).

Kayıp (kullanıcı kararı, adım 20): **hedef tutarsızlıkta en çok kapsam.** Denenen her eşik T (t_norm) için:
  1. ağaç T ile yeniden kurulur (kümeleme eşiği = T · clustering.threshold_scale, K14) — ya da `fixed_trees`
     verilirse indeks sabit kalır ve yalnızca sorgu eşiği değişir (ek deney);
  2. val sorguları o ağaçta aranır; kapı K15 kuralıyla yeniden seçilir (kritik tutarsızlık ≤ hedef olan en büyük g);
  3. L(T) = −served_rate(T). Hedef hiçbir g ile sağlanamıyorsa served = 0.
Spec'in kaybı (w1·Hata − w2·İsabet) seçimde KULLANILMAZ; bileşenleri (RMSE, hit) her kayıtta tutulur ve raporda
karşılaştırma olarak gösterilir.

Golden-section C++'ta (core_cpp/src/threshold_optimizer.cpp, `_kdtree_cpp.golden_section_search`); modül yoksa ya da
FASTXAI_USE_CPP=0 ise aynı algoritmanın Python hâli çalışır (aynı değerlendirme sırası ve sayılar; parite testi).
Arama aralığı: başlangıç ± threshold_optimizer.search_radius, K9 sınırıyla (t_norm·√d < sentinel_gap) kırpılır.
"""
import logging
import math
import os
import time

import numpy as np

from app.core.explanation_metrics import rmse, top1_match
from app.core.gate_rule import gate_curve, rule_from_config, select_gate
from app.core.kdtree_python import make_engine

log = logging.getLogger(__name__)

GR = 0.6180339887498949          # (sqrt(5)-1)/2 — spec §2.2 ile aynı sabit (C++'ta da aynı yazılır)


# --------------------------------------------------------------------------- golden-section
def _golden_python(loss_fn, lo: float, hi: float, tol: float, max_iter: int) -> dict:
    """C++ uygulamasının birebir Python karşılığı (spec §2.2)."""
    if not lo < hi:
        raise ValueError("golden_section_search: lo < hi olmalı")
    if not tol > 0:
        raise ValueError("golden_section_search: tol > 0 olmalı")
    if max_iter < 0:
        raise ValueError("golden_section_search: max_iter >= 0 olmalı")
    evals = []
    a, b = lo, hi

    def ev(x, it):
        f = float(loss_fn(x))
        evals.append({"eval_index": len(evals), "iteration": it, "x": x, "f": f, "a": a, "b": b})
        return f

    c = b - GR * (b - a)
    d = a + GR * (b - a)
    fc, fd = ev(c, 0), ev(d, 0)
    i = 0
    while i < max_iter and (b - a) > tol:
        if fc < fd:
            b = d
            d = c
            fd = fc
            c = b - GR * (b - a)
            fc = ev(c, i + 1)
        else:
            a = c
            c = d
            fc = fd
            d = a + GR * (b - a)
            fd = ev(d, i + 1)
        i += 1
    return {"x": (a + b) / 2.0, "a": a, "b": b, "n_iterations": i, "converged": (b - a) <= tol, "evaluations": evals}


def golden_section_search(loss_fn, lo: float, hi: float, tol: float, max_iter: int, backend: str = "auto") -> dict:
    """backend: "auto" (C++ varsa C++), "cpp", "python". Sonuçta kullanılan arka uç `backend` alanında."""
    if backend in ("auto", "cpp") and os.environ.get("FASTXAI_USE_CPP", "1") != "0":
        try:
            from app.core import _kdtree_cpp
            out = dict(_kdtree_cpp.golden_section_search(loss_fn, float(lo), float(hi), float(tol), int(max_iter)))
            out["evaluations"] = [dict(e) for e in out["evaluations"]]
            out["backend"] = "cpp"
            return out
        except ImportError:
            if backend == "cpp":
                raise
            log.warning("C++ modülü bulunamadı; golden-section Python'da çalışıyor")
    elif backend == "cpp":
        raise RuntimeError("FASTXAI_USE_CPP=0 iken backend='cpp' istendi")
    out = _golden_python(loss_fn, lo, hi, tol, max_iter)
    out["backend"] = "python"
    return out


# --------------------------------------------------------------------------- arama aralığı
def threshold_cap(config, d: int) -> float:
    """K9: t_norm · √d < sentinel_gap → izin verilen t_norm'un (dahil olmayan) üst sınırı."""
    return config.normalization.sentinel_gap / math.sqrt(d)


def search_bounds(config, d: int, t0: float) -> tuple[float, float]:
    """[t0 − r, t0 + r] ∩ (0, cap) — uçlardan birer `tolerance` içeride (sınırın kendisi geçersiz eşik)."""
    to = config.threshold_optimizer
    lo = max(t0 - to.search_radius, to.tolerance)
    hi = min(t0 + to.search_radius, threshold_cap(config, d) - to.tolerance)
    if not lo < hi:
        raise ValueError(f"Boş arama aralığı: [{lo}, {hi}] (t0={t0}, d={d})")
    return lo, hi


def threshold_squared_for(config, d: int, t_norm: float) -> float:
    """config.threshold_squared ile aynı dönüşüm (K9 denetimi dahil), ama verilen t_norm için."""
    threshold_real = t_norm * math.sqrt(d)
    if threshold_real >= config.normalization.sentinel_gap:
        raise ValueError(f"t_norm={t_norm} (d={d}) K9 sınırını aşıyor")
    return threshold_real ** 2


# --------------------------------------------------------------------------- kayıp
class ThresholdLoss:
    """L(T) = −(sunulan sorgu sayısı) / (sorgu sayısı), `kinds` ağaçları üzerinden (tek ağaç ya da ortak eşik).

    queries: {kind: (X_index val sorguları, shap_true)} — sorgular o ağacın kararına sahip val başvuruları.
    Yeniden kurma: points = {kind: (XI, XM, n_from_pool)}, model, threshold, shap_engine verilir.
    Sabit indeks: fixed_trees = {kind: TreeIndex}.
    Her değerlendirme `records` (ağaç başına bir satır) ve `curves` (g ızgarası) listelerine yazılır.
    """

    def __init__(self, config, scaler, kinds, queries, target: float, *, points=None, model=None, threshold=None,
                 shap_engine=None, fixed_trees=None, tag: str = "", gate_rule: tuple | None = None,
                 query_mask: dict | None = None):
        if (points is None) == (fixed_trees is None):
            raise ValueError("points (yeniden kurma) ya da fixed_trees (sabit indeks) verilmeli, ikisi birden değil")
        self.config, self.scaler, self.kinds, self.queries, self.target = config, scaler, list(kinds), queries, target
        self.points, self.model, self.threshold, self.shap_engine = points, model, threshold, shap_engine
        self.fixed_trees, self.tag = fixed_trees, tag
        # adım 22: kapı kuralı (K27 #2) ve sorgu maskesi (sınıra-yakınlık kolu: maskesi False olan sorgu sunulmaz)
        self.gate_rule = gate_rule or rule_from_config(config)
        self.query_mask = query_mask or {}
        self.records: list[dict] = []
        self.curves: list[dict] = []
        self.n_evals = 0
        self.last_trees: dict = {}      # son değerlendirmenin ağaçları (ölçümde test kümesi için)
        self.last_stats: dict = {}      # son kurulumun istatistikleri (adım 22: sıkıştırma, süreler, bellek)

    @property
    def mode(self) -> str:
        return "fixed_index" if self.fixed_trees is not None else "rebuild"

    def _tree(self, kind, thr_sq):
        if self.fixed_trees is not None:
            return self.fixed_trees[kind], None
        from app.core.index_builder import build_tree
        XI, XM, n_pool = self.points[kind]
        return build_tree(self.config, kind, XI, XM, self.shap_engine, self.model, self.threshold, self.scaler,
                          thr_sq, n_pool)

    def evaluate(self, t_norm: float) -> dict:
        t_norm = float(t_norm)
        d = self.scaler.d
        thr_sq = threshold_squared_for(self.config, d, t_norm)
        eval_index = self.n_evals
        self.n_evals += 1
        tot_q = tot_s = 0
        per_kind = {}
        for kind in self.kinds:
            t0 = time.perf_counter()
            tree, st = self._tree(kind, thr_sq)
            t_build = time.perf_counter() - t0
            self.last_trees[kind] = tree
            self.last_stats[kind] = st
            Xq, shap_q = self.queries[kind]
            t0 = time.perf_counter()
            eng = make_engine(self.config.engine.selected, tree.centroids, self.config.kdtree.leaf_size)
            idx, _ = eng.nearest_batch(Xq, thr_sq, self.config.kdtree.epsilon)
            t_query = time.perf_counter() - t0
            hit = idx != -1
            t1 = np.zeros(len(Xq), bool)
            t1[hit] = top1_match(tree.centroid_shap[idx[hit]], shap_q[hit])
            margin = np.full(len(Xq), np.nan)
            margin[hit] = tree.centroid_margin[idx[hit]]
            eligible = hit & self.query_mask[kind] if kind in self.query_mask else hit
            pts = gate_curve(eligible, margin, t1)
            best = select_gate(pts, self.target, *self.gate_rule)
            n_served = best["n_served"] if best else 0
            err = rmse(tree.centroid_shap[idx[hit]], shap_q[hit]) if hit.any() else np.array([np.nan])
            rec = {
                "tag": self.tag, "mode": self.mode, "eval_index": eval_index, "kinds": "+".join(self.kinds),
                "tree": kind, "t_norm": t_norm, "threshold_real": math.sqrt(thr_sq),
                "cluster_threshold_real": math.sqrt(thr_sq) * self.config.clustering.threshold_scale
                if self.fixed_trees is None else None,
                "n_queries": int(len(Xq)), "n_centroids": int(len(tree.centroids)),
                "hit_rate": float(hit.mean()), "top1_hit": float(t1[hit].mean()) if hit.any() else None,
                "rmse_hit": float(np.mean(err)),
                "gate": best["gate"] if best else None, "n_served": int(n_served),
                "served_rate": n_served / len(Xq),
                "critical_discrepancy": best["critical_discrepancy"] if best else None,
                "feasible": best is not None, "gate_rule": self.gate_rule[0],
                "n_wrong": best["n_wrong"] if best else 0,
                "build_seconds": round(t_build, 3) if self.fixed_trees is None else 0.0,
                "query_seconds": round(t_query, 4),
                "memory_mb": st["memory_mb"] if st else None,
                "centroid_decision_consistent_share": st["centroid_decision_consistent_share"] if st else None,
            }
            self.records.append(rec)
            self.curves.append({"tag": self.tag, "mode": self.mode, "eval_index": eval_index, "tree": kind,
                                "t_norm": t_norm, "points": pts})
            per_kind[kind] = rec
            tot_q += len(Xq)
            tot_s += n_served
        served = tot_s / tot_q
        log.info("%s[%s] T=%.5f → %s | kapsam %.4f", f"{self.tag} " if self.tag else "", self.mode, t_norm,
                 ", ".join(f"{k}: g={r['gate']} served={r['served_rate']:.4f} centroid={r['n_centroids']}"
                           for k, r in per_kind.items()), served)
        return {"t_norm": t_norm, "loss": -served, "served_rate": served, "per_tree": per_kind}

    def __call__(self, t_norm: float) -> float:
        return self.evaluate(t_norm)["loss"]


# --------------------------------------------------------------------------- seçimin uygulanması
def apply_selection(config, selection: dict) -> None:
    """Seçilen eşik(ler)i ve kapıları config'e BELLEKTE işler (dynamic_threshold yolu; config.yaml değişmez)."""
    kd, c = config.kdtree, config.cache
    if selection["dual_threshold"]:
        kd.dual_threshold = True
        for k, t in selection["threshold_normalized"].items():
            setattr(kd, f"threshold_normalized_{k}", float(t))
    else:
        kd.dual_threshold = False
        kd.threshold_normalized = float(selection["threshold_normalized"])
    c.margin_gate_enabled, c.dual_gate = True, True
    for k, g in selection["margin_gate"].items():
        setattr(c, f"margin_gate_{k}", float(g))


def val_queries(config, matrices, model, threshold, X_index, shap_engine) -> dict:
    """{kind: (X_index val, shap_true)} — her ağacın kararına sahip val başvuruları."""
    from app.core.router import ACCEPT, REJECT
    X_val = matrices["val"][1]
    shap_val = shap_engine.explain(X_val)
    rej = model.predict_proba(X_val) >= threshold
    return {ACCEPT: (X_index["val"][~rej], shap_val[~rej]), REJECT: (X_index["val"][rej], shap_val[rej])}


def optimize(config, scaler, queries, points, model, threshold, shap_engine, backend: str = "auto",
             tag: str = "") -> dict:
    """Golden-section'ı config'e göre çalıştırır: dual_threshold → ağaç başına iki arama; değilse tek ortak arama.

    Döner: {"selection": apply_selection'a verilecek sözlük, "searches": her aramanın sonucu ve izi}.
    """
    from app.core.router import ACCEPT, REJECT
    kd, to = config.kdtree, config.threshold_optimizer
    groups = [[ACCEPT], [REJECT]] if kd.dual_threshold else [[ACCEPT, REJECT]]
    searches, thresholds, gates = {}, {}, {}
    for kinds in groups:
        name = kinds[0] if len(kinds) == 1 else "common"
        t0 = getattr(kd, f"threshold_normalized_{kinds[0]}") if kd.dual_threshold else kd.threshold_normalized
        lo, hi = search_bounds(config, scaler.d, t0)
        loss = ThresholdLoss(config, scaler, kinds, {k: queries[k] for k in kinds}, config.cache.margin_gate_target,
                             points=points, model=model, threshold=threshold, shap_engine=shap_engine,
                             tag=f"{tag}{name}")
        t_start = time.perf_counter()
        res = golden_section_search(loss, lo, hi, to.tolerance, to.max_iterations, backend)
        final = loss.evaluate(res["x"])           # sonuç noktasında kapı (ve kapsam)
        res.update({"t0": t0, "lo": lo, "hi": hi, "seconds": round(time.perf_counter() - t_start, 1),
                    "final": final, "records": loss.records, "curves": loss.curves})
        searches[name] = res
        for k in kinds:
            thresholds[k] = res["x"]
            g = final["per_tree"][k]["gate"]
            if g is None:
                log.warning("[%s] seçilen eşikte hedef tutarsızlık hiçbir kapıyla sağlanmıyor: kapı 0 (sunum yok)", k)
                g = 0.0
            gates[k] = g
    selection = {"dual_threshold": bool(kd.dual_threshold), "margin_gate": gates,
                 "threshold_normalized": thresholds if kd.dual_threshold else thresholds[ACCEPT]}
    return {"selection": selection, "searches": searches}


def optimize_thresholds_for_build(config, matrices, model, threshold, scaler, X_index, points, shap_engine) -> dict:
    """index_builder.build içinden (dynamic_threshold: true): arar, config'e bellekte uygular, özet döndürür."""
    queries = val_queries(config, matrices, model, threshold, X_index, shap_engine)
    out = optimize(config, scaler, queries, points, model, threshold, shap_engine)
    apply_selection(config, out["selection"])
    log.info("dynamic_threshold: seçilen %s", out["selection"])
    summary = {"selection": out["selection"], "selected_on": "val",
               "loss": "−served_rate (kritik tutarsızlık ≤ cache.margin_gate_target, kapı eşik başına yeniden seçilir)",
               "searches": {n: {k: s[k] for k in ("x", "a", "b", "n_iterations", "converged", "backend", "t0", "lo",
                                                 "hi", "seconds")} | {"n_evaluations": len(s["evaluations"])}
                            for n, s in out["searches"].items()}}
    return summary
