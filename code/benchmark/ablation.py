"""Adım 22 — Bileşen taramaları (çevrimdışı, val üzerinde seçim; K23, K27).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.ablation phase1        # bütün tek etken kolları
    .venv/bin/python -m benchmark.ablation phase1 base d5          # yalnızca adı verilen kollar
    .venv/bin/python -m benchmark.ablation status                  # hangi kol bitti
    .venv/bin/python -m benchmark.ablation collect                 # kol sonuçlarını results/ verisine topla

Her kol (K27 kararları):
  1. öznitelik uzayı (d, öznitelik kolu) → IndexScaler X_fit'te yeniden fit (K2 adım 9), X_index
  2. kurulum noktaları (havuz kolu: centroid_pool kayıtları MODELİN kararına göre ilgili ağaca, fit'ten sonra; K5)
  3. AĞAÇ BAŞINA golden-section (K25 kaybı: −served_rate; her denenen T'de ağaç yeniden kurulur, kapı val'de yeniden
     seçilir) — kapı kuralı K27 #2: kritik tutarsızlığın %95 Wilson GA üst sınırı ≤ hedef (`wilson_upper`)
  4. seçilen eşik 4 haneye yuvarlanır ve O noktada son kurulum yapılır (config'e yazılacak değer, K25 deseni)
  5. val'de sorgu düzeyinde değerlendirme: hit, served, top-1, ilk-3, kosinüs, RMSE, Kendall τ (sunulanlarda),
     sınır bandı kırılımı; bootstrap %95 GA (kapsam, kritik tutarsızlık); Wilson GA
  6. maliyet: centroid sayısı, indeks belleği, kurulum süresi (kümeleme / centroid SHAP), tekil sorgu p50/p99 (C++)
  7. ek: adım 20 eşikleriyle (0,0793 / 0,0923) aynı kol, yalnızca kapı yeniden (sabit eşik karşılaştırması)

Test kümesi seçimde KULLANILMAZ (K15, K23). Ara sonuçlar artifacts/step22/ altında (git'te değil; kaldığı yerden
devam eder); rapor verisi `collect` ile results/step22_karsilastirmalar/bilesenler/data/ altına yazılır.
"""
import copy
import gc
import json
import logging
import math
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import load_config

log = logging.getLogger(__name__)
STEP22 = "step22_karsilastirmalar"
SPLITS_ALL = ("fit", "val", "test", "centroid_pool")
DERIVED = {"CREDIT_GOODS_RATIO": ("AMT_CREDIT", "AMT_GOODS_PRICE")}   # K12 B kolu: yalnızca X_index'e
STEP20_T = {"accept": 0.0793, "reject": 0.0923}
SEARCH_LO, SEARCH_HI = 0.01, 0.30            # verilenKararlarAdim22 D1: her kol için geniş, ortak aralık
GRID_STEP = 0.02                             # D1: kaba ızgara → golden-section en iyi ızgara noktasının ±1 adımında
BOOT_B, BOOT_SEED = 1000, 42
LAT_N, LAT_ROUNDS, LAT_WARMUP = 3000, 2, 200


def work_dir(config) -> Path:
    p = config.path("artifacts_dir") / "step22"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ======================================================================== bağlam (bir kez yüklenir)
class Ctx:
    """model verilirse (adım 22 tohum deneyi) onun kararı / eşiği / bandı kullanılır; yoksa sistemin modeli."""

    def __init__(self, config, splits=SPLITS_ALL, model=None, threshold=None, delta=None, matrices=None):
        from app.models.decision import is_near_boundary, load_record
        from app.models.xgboost_model import XGBModel, model_dir
        from app.pipeline.preprocessing import build_model_matrices
        from app.tasks.shap_engine import ShapEngine
        t0 = time.perf_counter()
        self.config = config
        if matrices is None:
            matrices, _, _ = build_model_matrices(config)
        self.X = {s: matrices[s][1] for s in splits}
        self.y = {s: matrices[s][2].to_numpy() for s in ("fit", "val")}
        del matrices
        self.is_main = model is None
        if model is None:
            self.model = XGBModel.load(model_dir(config))
            rec = load_record(config, self.model.version)
            self.threshold, self.delta = float(rec["decision_threshold"]), float(rec["band"]["delta"])
        else:
            self.model, self.threshold, self.delta = model, float(threshold), float(delta)
        self.p = {s: self.model.predict_proba(self.X[s]) for s in splits}
        self.rej = {s: self.p[s] >= self.threshold for s in splits}
        self.near = {s: is_near_boundary(self.p[s], self.threshold, self.delta) for s in splits}
        self.engine = ShapEngine(self.model, config.shap.backend, nthread=8)
        self.feature_names = list(self.engine.feature_names)
        self._XM, self._shap = {}, {}
        self.work = work_dir(config)
        log.info("Bağlam yüklendi (%.1f s): %s", time.perf_counter() - t0, {s: len(v) for s, v in self.X.items()})

    def XM(self, split) -> np.ndarray:
        if split not in self._XM:
            self._XM[split] = self.X[split].to_numpy(np.float32)
        return self._XM[split]

    def shap(self, split) -> np.ndarray:
        """Gerçek TreeSHAP (shap_true); diskte önbellek (model sürümüne bağlı)."""
        if split not in self._shap:
            f = self.work / f"shap_{split}_{self.model.version}.npy"
            if f.exists():
                self._shap[split] = np.load(f)
            else:
                t0 = time.perf_counter()
                self._shap[split] = self.engine.explain(self.X[split]).astype(np.float32)
                np.save(f, self._shap[split])
                log.info("shap_true[%s] hesaplandı (%.1f s)", split, time.perf_counter() - t0)
        return self._shap[split]


# ======================================================================== öznitelik sıralaması ve uzaylar
def feature_ranking(ctx) -> dict:
    """IG → VIF sıralaması bir kez, sınırsız d ile (oran kuralı durdurana kadar): d = k → ilk k öznitelik.

    select_features'ın döngüsü aynı önekle ilerlediği için max_features = k ile çalıştırmak bu listenin ilk k elemanını
    verir (baseline d = 10 için denetlenir)."""
    f = ctx.work / f"feature_ranking_{ctx.model.version}.json"
    if f.exists():
        return json.loads(f.read_text())
    from app.pipeline.feature_selection import load_selected_features, select_features
    cfg = copy.deepcopy(ctx.config)
    cfg.feature_selection.max_features = 10_000
    t0 = time.perf_counter()
    res = select_features(ctx.X["fit"], ctx.rej["fit"].astype(np.int64), cfg)
    res["seconds"] = round(time.perf_counter() - t0, 1)
    base = load_selected_features(ctx.config)
    if ctx.is_main and res["selected_features"][: len(base)] != base:
        raise RuntimeError(f"Sıralamanın öneki mevcut seçimle aynı değil: {res['selected_features'][:len(base)]} ↔ {base}")
    f.write_text(json.dumps(res, indent=2, ensure_ascii=False))
    log.info("Öznitelik sıralaması: %d öznitelik (oran için gereken %d), %.0f s", len(res["selected_features"]),
             res["n_features_needed_for_ratio"], res["seconds"])
    return res


def resolve_features(ctx, spec) -> list[str]:
    rank = feature_ranking(ctx)["selected_features"]
    d = spec.get("d", 10)
    if d == "ratio":
        d = feature_ranking(ctx)["n_features_needed_for_ratio"]
    feats = list(rank[:d])
    for extra in spec.get("extra_features", []):
        if extra in feats:
            raise ValueError(f"{extra} zaten seçili")
        feats.append(extra)
    return feats


def slim_frame(X: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    base = [f for f in features if f not in DERIVED]
    out = X[base].copy()
    for f in features:
        if f in DERIVED:
            a, b = DERIVED[f]
            with np.errstate(divide="ignore", invalid="ignore"):
                r = X[a].to_numpy(np.float64) / X[b].to_numpy(np.float64)
            r[~np.isfinite(r)] = np.nan
            out[f] = r
    return out[features]


def make_space(ctx, features: list[str], splits=("fit", "val", "test", "centroid_pool")):
    from app.pipeline.normalization import IndexScaler
    scaler = IndexScaler.from_config(ctx.config).fit(slim_frame(ctx.X["fit"], features), features, degenerate="minmax")
    if scaler.degenerate_columns:
        log.warning("yüzdelik sınırı çakışan sütunlar min–max ile ölçeklendi (D6): %s", scaler.degenerate_columns)
    XI = {s: scaler.transform(slim_frame(ctx.X[s], features)) for s in splits if s in ctx.X}
    return XI, scaler


def arm_points(ctx, XI, pool: str) -> dict:
    """{kind: (X_index, X_model, havuzdan gelen)} — modelin KARARINA göre; havuz kayıtları fit'ten SONRA (sabit sıra)."""
    out = {}
    for kind in ("accept", "reject"):
        m = ctx.rej["fit"] if kind == "reject" else ~ctx.rej["fit"]
        xi, xm, n_pool = XI["fit"][m], ctx.XM("fit")[m], 0
        if pool in (kind, "both"):
            pm = ctx.rej["centroid_pool"] if kind == "reject" else ~ctx.rej["centroid_pool"]
            xi = np.concatenate([xi, XI["centroid_pool"][pm]])
            xm = np.concatenate([xm, ctx.XM("centroid_pool")[pm]])
            n_pool = int(pm.sum())
        out[kind] = (np.ascontiguousarray(xi), xm, n_pool)
    return out


# ======================================================================== kollar
def arm_specs(ctx=None) -> list[dict]:
    """Tek etken kolları (K23 #2): her biri temel yapılandırmadan (d 10, ölçek 0,5, havuz yok, sınır kapısı kapalı,
    kural wilson_upper, hedef 0,25) yalnızca bir etkende ayrılır."""
    B = {"d": 10, "scale": 0.5, "pool": "none", "boundary": False, "rule": "wilson_upper", "target": 0.25}
    S = []

    def arm(name, group, label, **kw):
        S.append({**B, **kw, "name": name, "group": group, "label": label})

    arm("base", "temel", "Temel (d 10, ölçek 0,5, Wilson kuralı)")
    arm("rule_point", "kural", "Pay yok (nokta ≤ %25)", rule="point")
    arm("rule_fixed24", "kural", "Sabit pay (nokta ≤ %24)", rule="point", target=0.24)
    for d in (5, 11, 15, 20, "ratio"):
        arm(f"d{d}", "d", f"d = {d}" if d != "ratio" else "d = oran (%90 bilgi)", d=d)
    # D7: en iyi d ızgaranın kenarında (5) çıktı → 5–10 arası ve (yalnızca bulgu, min_features = 5 altı) 3, 4
    for d in (6, 7, 8, 4, 3):
        arm(f"d{d}", "d", f"d = {d}" + (" (min_features altı, aday değil)" if d < 5 else ""), d=d)
    arm("feat_amt_credit", "oznitelik", "AMT_CREDIT zorla (d 11)", extra_features=["AMT_CREDIT"])
    arm("feat_credit_goods", "oznitelik", "AMT_CREDIT / AMT_GOODS_PRICE (d 11)", extra_features=["CREDIT_GOODS_RATIO"])
    for sc in (1.0, 0.75, 0.35, 0.25):
        arm(f"scale{sc}", "olcek", f"Kümeleme ölçeği {str(sc).replace('.', ',')}", scale=sc)
    for p in ("reject", "accept", "both"):
        arm(f"pool_{p}", "havuz", {"reject": "Havuz: red ağacı", "accept": "Havuz: onay ağacı",
                                   "both": "Havuz: iki ağaç"}[p], pool=p)
    arm("boundary", "sinir", "Sınıra-yakınlık kapısı açık", boundary=True)
    return S


def arm_config(ctx, spec):
    cfg = copy.deepcopy(ctx.config)
    cfg.clustering.threshold_scale = float(spec["scale"])
    cfg.cache.margin_gate_rule = spec["rule"]
    cfg.cache.margin_gate_target = float(spec["target"])
    cfg.kdtree.dual_threshold = True
    return cfg


# ======================================================================== değerlendirme
def bootstrap_ci(served: np.ndarray, wrong: np.ndarray, groups: dict, B=BOOT_B, seed=BOOT_SEED) -> dict:
    """Sorgu düzeyinde yeniden örnekleme: kapsam ve kritik tutarsızlığın %95 yüzdelik GA'sı (grup başına)."""
    rng = np.random.default_rng(seed)
    out = {}
    for g, mask in groups.items():
        idx_all = np.flatnonzero(mask)
        n = len(idx_all)
        if n == 0:
            continue
        sv, wr = served[idx_all], wrong[idx_all]
        cov, dis = np.empty(B), np.empty(B)
        for b in range(B):
            i = rng.integers(0, n, n)
            s = sv[i]
            ns = s.sum()
            cov[b] = ns / n
            dis[b] = wr[i].sum() / ns if ns else np.nan
        out[g] = {"served_rate_ci": [float(np.percentile(cov, 2.5)), float(np.percentile(cov, 97.5))],
                  "critical_discrepancy_ci": [float(np.nanpercentile(dis, 2.5)), float(np.nanpercentile(dis, 97.5))]}
    return out


def evaluate(ctx, cfg, trees, t_norm: dict, gates: dict, XI_q, split: str, boundary: bool, d: int,
             with_kendall: bool = True) -> tuple[dict, pd.DataFrame]:
    """Verilen ağaçlar, eşikler ve kapılarla bir sorgu kümesinde ölçüm (kapı burada SEÇİLMEZ)."""
    from app.core.explanation_metrics import cosine_similarity, kendall_tau, rmse, top1_match, topk_overlap
    from app.core.gate_rule import wilson_interval
    from app.core.kdtree_python import make_engine
    from app.core.threshold_optimizer import threshold_squared_for
    shap_true = ctx.shap(split)
    n = len(XI_q)
    cols = {k: np.zeros(n, t) for k, t in (("hit", bool), ("served", bool), ("top1", bool), ("eligible", bool))}
    cols.update({k: np.full(n, np.nan) for k in ("dist_rel", "margin", "top3", "cosine", "rmse", "kendall")})
    cols["centroid_id"] = np.full(n, -1, np.int64)
    tree_col = np.where(ctx.rej[split], "reject", "accept")
    for kind in ("accept", "reject"):
        rows = np.flatnonzero(tree_col == kind)
        tree = trees[kind]
        thr_sq = threshold_squared_for(cfg, d, t_norm[kind])
        eng = make_engine(cfg.engine.selected, tree.centroids, cfg.kdtree.leaf_size)
        idx, sq = eng.nearest_batch(XI_q[rows], thr_sq, cfg.kdtree.epsilon)
        hit = idx != -1
        r_hit = rows[hit]
        cols["hit"][rows] = hit
        cols["centroid_id"][rows] = idx
        cols["dist_rel"][r_hit] = np.sqrt(sq[hit] / thr_sq)
        cols["margin"][r_hit] = tree.centroid_margin[idx[hit]]
        a, b = tree.centroid_shap[idx[hit]], shap_true[r_hit]
        cols["top1"][r_hit] = top1_match(a, b)
        cols["top3"][r_hit] = topk_overlap(a, b, 3)
        cols["cosine"][r_hit] = cosine_similarity(a, b)
        cols["rmse"][r_hit] = rmse(a, b)
        elig = hit & (~ctx.near[split][rows] if boundary else True)
        cols["eligible"][rows] = elig
        m = np.nan_to_num(cols["margin"][rows], nan=np.inf)
        cols["served"][rows] = elig & (m <= gates[kind])
    if with_kendall:
        s = np.flatnonzero(cols["served"])
        sid = cols["centroid_id"][s]
        cs = np.empty((len(s), shap_true.shape[1]), np.float32)
        for kind in ("accept", "reject"):
            k = tree_col[s] == kind
            cs[k] = trees[kind].centroid_shap[sid[k]]
        cols["kendall"][s] = kendall_tau(cs, shap_true[s])
    df = pd.DataFrame({"split": split, "row": np.arange(n), "tree": tree_col, "near_boundary": ctx.near[split],
                       **cols})
    served, wrong = df["served"].to_numpy(), (df["served"] & ~df["top1"]).to_numpy()
    groups = {"overall": np.ones(n, bool), "accept": tree_col == "accept", "reject": tree_col == "reject",
              "near": ctx.near[split], "far": ~ctx.near[split]}
    summ = {}
    for g, mask in groups.items():
        sub = df[mask]
        sv = sub[sub["served"]]
        ns, nw = int(len(sv)), int((~sv["top1"]).sum())
        summ[g] = {"n": int(len(sub)), "hit_rate": float(sub["hit"].mean()), "served_rate": ns / len(sub),
                   "n_served": ns, "n_wrong": nw,
                   "critical_discrepancy": nw / ns if ns else None,
                   "critical_discrepancy_wilson": list(wilson_interval(nw, ns, 0.95)),
                   "top1_served": float(sv["top1"].mean()) if ns else None,
                   "top3_served": float(sv["top3"].mean()) if ns else None,
                   "cosine_served": float(sv["cosine"].mean()) if ns else None,
                   "rmse_served": float(sv["rmse"].mean()) if ns else None,
                   "kendall_served": float(sv["kendall"].mean()) if (ns and with_kendall) else None,
                   "top1_hit": float(sub.loc[sub["hit"], "top1"].mean()) if sub["hit"].any() else None}
    for g, ci in bootstrap_ci(served, wrong, groups).items():
        summ[g].update(ci)
    return summ, df


def single_latency(cfg, trees, t_norm, XI_q, rej, d, n=LAT_N, rounds=LAT_ROUNDS, seed=42) -> dict:
    """Tekil sorgu süresi (API yolu; seçili motor, sorgu başına perf_counter_ns, gc kapalı). Gösterge niteliğinde:
    adım 19 protokolü (soğuma, boşta kapısı) burada uygulanmaz; K27 #1 maliyet kısıtı (p99 ≤ 1 ms) bunun çok üstünde."""
    from app.core.kdtree_python import make_engine
    from app.core.threshold_optimizer import threshold_squared_for
    rng = np.random.default_rng(seed)
    ns_all = {"accept": [], "reject": []}
    for kind in ("accept", "reject"):
        rows = np.flatnonzero(rej == (kind == "reject"))
        q = XI_q[rng.choice(rows, min(n, len(rows)), replace=False)]
        eng = make_engine(cfg.engine.selected, trees[kind].centroids, cfg.kdtree.leaf_size)
        thr = threshold_squared_for(cfg, d, t_norm[kind])
        eps = cfg.kdtree.epsilon
        for v in q[:LAT_WARMUP]:
            eng.nearest(v, thr, eps)
        gc.disable()
        try:
            for _ in range(rounds):
                for v in q:
                    t = time.perf_counter_ns()
                    eng.nearest(v, thr, eps)
                    ns_all[kind].append(time.perf_counter_ns() - t)
        finally:
            gc.enable()
    out = {}
    for k, v in list(ns_all.items()) + [("overall", ns_all["accept"] + ns_all["reject"])]:
        a = np.array(v) / 1000.0
        out[k] = {"p50_us": float(np.percentile(a, 50)), "p95_us": float(np.percentile(a, 95)),
                  "p99_us": float(np.percentile(a, 99)), "n": int(len(a))}
    return out


def build_at(ctx, cfg, scaler, points, kind, t_norm, gate_rule, target, queries, qmask, tag):
    """Tek eşikte kur + kapıyı seç (ThresholdLoss.evaluate ile aynı yol)."""
    from app.core.threshold_optimizer import ThresholdLoss
    loss = ThresholdLoss(cfg, scaler, [kind], {kind: queries[kind]}, target, points=points, model=ctx.model,
                         threshold=ctx.threshold, shap_engine=ctx.engine, tag=tag, gate_rule=gate_rule,
                         query_mask=qmask)
    ev = loss.evaluate(t_norm)
    return loss, ev


def run_arm(ctx, spec: dict, force: bool = False, keep_trees: bool = False) -> dict:
    from app.core.threshold_optimizer import ThresholdLoss, golden_section_search, threshold_cap
    out_json = ctx.work / "arms" / f"{spec['name']}.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    if out_json.exists() and not force:
        log.info("[%s] zaten var, atlanıyor", spec["name"])
        return json.loads(out_json.read_text())
    t_arm = time.perf_counter()
    cfg = arm_config(ctx, spec)
    features = resolve_features(ctx, spec)
    XI, scaler = make_space(ctx, features)
    d = scaler.d
    points = arm_points(ctx, XI, spec["pool"])
    shap_val = ctx.shap("val")
    rej_v = ctx.rej["val"]
    queries = {"accept": (XI["val"][~rej_v], shap_val[~rej_v]), "reject": (XI["val"][rej_v], shap_val[rej_v])}
    qmask = ({"accept": ~ctx.near["val"][~rej_v], "reject": ~ctx.near["val"][rej_v]} if spec["boundary"] else None)
    rule = (spec["rule"], float(cfg.cache.margin_gate_confidence))
    to = cfg.threshold_optimizer
    lo, hi = SEARCH_LO, min(SEARCH_HI, threshold_cap(cfg, d) - to.tolerance)
    log.info("[%s] d=%d %s | ölçek %.2f | havuz %s | sınır %s | kural %s hedef %.2f | aralık [%.3f, %.4f]",
             spec["name"], d, features, spec["scale"], spec["pool"], spec["boundary"], rule[0], spec["target"], lo, hi)

    trees, t_sel, gates, searches, build_stats, records = {}, {}, {}, {}, {}, []
    for kind in ("accept", "reject"):
        loss = ThresholdLoss(cfg, scaler, [kind], {kind: queries[kind]}, spec["target"], points=points,
                             model=ctx.model, threshold=ctx.threshold, shap_engine=ctx.engine,
                             tag=f"{spec['name']}:{kind}", gate_rule=rule, query_mask=qmask)
        t0 = time.perf_counter()
        # D1: kayıp (Wilson kuralıyla kapsam) tek tepeli değil (kapı ızgarası basamaklı) → önce kaba ızgara, sonra
        # golden-section en iyi ızgara noktasının ±1 adım çevresinde; seçilen = değerlendirilen en iyi nokta
        grid = [round(x, 4) for x in np.arange(max(lo, GRID_STEP), hi + 1e-9, GRID_STEP)]
        grid_ev = {t: loss.evaluate(t)["served_rate"] for t in grid}
        g_best = max(grid, key=lambda t: (grid_ev[t], -t))
        glo, ghi = max(lo, g_best - GRID_STEP), min(hi, g_best + GRID_STEP)
        res = golden_section_search(loss, glo, ghi, to.tolerance, to.max_iterations)
        t_gold = round(res["x"], 4)
        final_gold = loss.evaluate(t_gold)
        if grid_ev[g_best] > final_gold["served_rate"]:
            t_final, source = g_best, "grid"
            final = loss.evaluate(t_final)              # son kurulum seçilen noktada (last_trees/last_stats)
        else:
            t_final, source, final = t_gold, "golden", final_gold
        g = final["per_tree"][kind]["gate"]
        trees[kind], t_sel[kind], gates[kind] = loss.last_trees[kind], t_final, (g if g is not None else 0.0)
        st = loss.last_stats[kind]
        build_stats[kind] = {k: st[k] for k in ("n_points", "n_points_from_centroid_pool", "n_centroids",
                                                "compression_ratio", "singleton_share_of_centroids",
                                                "n_partitions_used", "centroid_decision_consistent_share",
                                                "memory_mb", "seconds")}
        searches[kind] = {"x": res["x"], "a": res["a"], "b": res["b"], "n_iterations": res["n_iterations"],
                          "converged": res["converged"], "backend": res["backend"], "lo": glo, "hi": ghi,
                          "range": [lo, hi], "grid": grid_ev, "grid_best": g_best, "golden_t": t_gold,
                          "golden_served": final_gold["served_rate"], "selected_from": source,
                          "seconds": round(time.perf_counter() - t0, 1), "selected_t": t_final, "gate": gates[kind],
                          "at_bound": bool(min(t_final - lo, hi - t_final) < 2 * to.tolerance),
                          "n_builds": loss.n_evals,
                          "evaluations": res["evaluations"]}
        records += loss.records
        log.info("[%s:%s] T=%.4f g=%.2f kapsam %.4f (%.0f s)", spec["name"], kind, t_final, gates[kind],
                 final["per_tree"][kind]["served_rate"], searches[kind]["seconds"])

    # sabit eşik karşılaştırması (adım 20 eşikleri, kapı yeniden): yalnızca indeksi değiştiren kollarda anlamlı
    fixed = {}
    if spec.get("fixed_compare", True):
        for kind in ("accept", "reject"):
            if STEP20_T[kind] >= threshold_cap(cfg, d):
                continue
            _, ev = build_at(ctx, cfg, scaler, points, kind, STEP20_T[kind], rule, spec["target"], queries, qmask,
                             f"{spec['name']}:{kind}:t20")
            r = ev["per_tree"][kind]
            fixed[kind] = {k: r[k] for k in ("t_norm", "gate", "served_rate", "n_served", "critical_discrepancy",
                                            "n_centroids", "hit_rate", "memory_mb")}

    summ, df = evaluate(ctx, cfg, trees, t_sel, gates, XI["val"], "val", spec["boundary"], d)
    lat = single_latency(cfg, trees, t_sel, XI["val"], ctx.rej["val"], d)
    mem = sum(b["memory_mb"] for b in build_stats.values())
    result = {
        "spec": spec, "features": features, "d": d, "degenerate_columns": scaler.degenerate_columns, "t_norm": t_sel, "gates": gates, "val": summ,
        "build": build_stats, "index_memory_mb": round(mem, 2),
        "n_centroids_total": int(sum(b["n_centroids"] for b in build_stats.values())),
        "latency_single_us": lat, "searches": searches, "fixed_step20_thresholds": fixed,
        "seconds_total": round(time.perf_counter() - t_arm, 1),
        "model_version": ctx.model.version, "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    pd.DataFrame(records).to_csv(ctx.work / "arms" / f"{spec['name']}_records.csv.gz", index=False)
    df.drop(columns=["split"]).to_csv(ctx.work / "arms" / f"{spec['name']}_queries_val.csv.gz", index=False,
                                      float_format="%.5g")
    if keep_trees:
        save_trees(ctx, spec["name"], trees, scaler, t_sel, gates)
    out_json.write_text(json.dumps(result, indent=1, ensure_ascii=False, default=float))
    o = summ["overall"]
    log.info("[%s] BİTTİ %.0f s | val kapsam %.4f [%.4f, %.4f] | tutarsızlık %.4f | onay %.4f / red %.4f | "
             "centroid %d | bellek %.1f MB | p99 %.1f µs", spec["name"], result["seconds_total"], o["served_rate"],
             *o["served_rate_ci"], o["critical_discrepancy"] or float("nan"),
             summ["accept"]["critical_discrepancy"] or float("nan"), summ["reject"]["critical_discrepancy"] or float("nan"),
             result["n_centroids_total"], mem, lat["overall"]["p99_us"])
    return result


def save_trees(ctx, name, trees, scaler, t_sel, gates):
    d = ctx.work / "trees" / name
    d.mkdir(parents=True, exist_ok=True)
    for kind, t in trees.items():
        np.savez_compressed(d / f"{kind}_tree.npz", centroids=t.centroids, centroid_shap=t.centroid_shap,
                            centroid_margin=t.centroid_margin, n_members=t.n_members)
    (d / "meta.json").write_text(json.dumps({"scaler": scaler.to_dict(), "t_norm": t_sel, "gates": gates,
                                             "model_version": ctx.model.version}, indent=1))


def rebuild_arm(ctx, spec: dict, t_sel: dict, gates: dict | None = None):
    """Kayıtlı bir kolun ağaçlarını seçilmiş eşiklerle yeniden kurar (golden-section yok; belirlenimci).
    Döner: (cfg, trees, scaler, XI, build_stats)."""
    from app.core.index_builder import build_tree
    from app.core.threshold_optimizer import threshold_squared_for
    cfg = arm_config(ctx, spec)
    features = resolve_features(ctx, spec)
    XI, scaler = make_space(ctx, features)
    points = arm_points(ctx, XI, spec["pool"])
    trees, stats = {}, {}
    for kind in ("accept", "reject"):
        xi, xm, n_pool = points[kind]
        thr_sq = threshold_squared_for(cfg, scaler.d, t_sel[kind])
        trees[kind], stats[kind] = build_tree(cfg, kind, xi, xm, ctx.engine, ctx.model, ctx.threshold, scaler, thr_sq,
                                              n_pool, gate=(gates or {}).get(kind))
    return cfg, trees, scaler, XI, stats


# ======================================================================== durum ve toplama
def specs_with_combos(config) -> list[dict]:
    f = work_dir(config) / "combos.json"
    return arm_specs() + (json.loads(f.read_text()) if f.exists() else [])


def status(config):
    w = work_dir(config) / "arms"
    for s in specs_with_combos(config):
        f = w / f"{s['name']}.json"
        if f.exists():
            r = json.loads(f.read_text())
            o = r["val"]["overall"]
            print(f"✅ {s['name']:<20} kapsam {o['served_rate']:.4f}  tutarsızlık {o['critical_discrepancy']:.4f}  "
                  f"T {r['t_norm']}  g {r['gates']}  {r['seconds_total']:.0f} s")
        else:
            print(f"⏳ {s['name']}")


def conditions(config, extra: dict | None = None) -> dict:
    from benchmark.report_style import git_info
    commit, dirty = git_info()
    return {"machine": f"{platform.machine()} {platform.system()} {platform.release()}", "cpu_count": os.cpu_count(),
            "python": sys.version.split()[0], "git_commit": commit, "git_uncommitted_changes": dirty,
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "engine": config.engine.selected, "leaf_size": config.kdtree.leaf_size, **(extra or {})}


def collect(config) -> list[Path]:
    """artifacts/step22/arms/*.json → results/step22_karsilastirmalar/bilesenler/data/ (rapor verisi)."""
    from benchmark.report_style import step_dirs
    dirs = step_dirs(f"{STEP22}/bilesenler")
    w = work_dir(config) / "arms"
    rows, trace, gate_rows, qs, full = [], [], [], [], {}
    for s in specs_with_combos(config):
        f = w / f"{s['name']}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        full[s["name"]] = {k: v for k, v in r.items() if k != "searches"} | {
            "searches": {k: {kk: vv for kk, vv in v.items() if kk != "evaluations"} for k, v in r["searches"].items()}}
        for g in ("overall", "accept", "reject", "near", "far"):
            v = r["val"].get(g)
            if not v:
                continue
            row = {"arm": s["name"], "group": s["group"], "label": s["label"], "subset": g, "d": r["d"],
                   "scale": s["scale"], "pool": s["pool"], "boundary": s["boundary"], "rule": s["rule"],
                   "target": s["target"], "features": "|".join(r["features"]),
                   "t_norm": r["t_norm"].get(g) if g in ("accept", "reject") else None,
                   "gate": r["gates"].get(g) if g in ("accept", "reject") else None}
            for k, val in v.items():
                if isinstance(val, list):
                    row[f"{k}_lo"], row[f"{k}_hi"] = val
                else:
                    row[k] = val
            if g in ("accept", "reject"):
                b = r["build"][g]
                row.update({"n_centroids": b["n_centroids"], "n_points": b["n_points"], "memory_mb": b["memory_mb"],
                            "compression_ratio": b["compression_ratio"],
                            "singleton_share": b["singleton_share_of_centroids"],
                            "n_partitions_used": b["n_partitions_used"],
                            "decision_consistent_share": b["centroid_decision_consistent_share"],
                            "clustering_s": b["seconds"]["clustering"], "centroid_shap_s": b["seconds"]["centroid_shap"],
                            "query_p50_us": r["latency_single_us"][g]["p50_us"],
                            "query_p99_us": r["latency_single_us"][g]["p99_us"]})
                fx = r["fixed_step20_thresholds"].get(g)
                if fx:
                    row.update({"fixed_t20_served_rate": fx["served_rate"], "fixed_t20_gate": fx["gate"],
                                "fixed_t20_critical_discrepancy": fx["critical_discrepancy"],
                                "fixed_t20_n_centroids": fx["n_centroids"]})
            else:
                row.update({"n_centroids": r["n_centroids_total"], "memory_mb": r["index_memory_mb"],
                            "query_p50_us": r["latency_single_us"]["overall"]["p50_us"],
                            "query_p99_us": r["latency_single_us"]["overall"]["p99_us"]})
                if g == "overall" and len(r["fixed_step20_thresholds"]) == 2:
                    fx = r["fixed_step20_thresholds"]
                    na, nr = r["val"]["accept"]["n"], r["val"]["reject"]["n"]
                    row["fixed_t20_served_rate"] = (fx["accept"]["n_served"] + fx["reject"]["n_served"]) / (na + nr)
            row["seconds_total"] = r["seconds_total"]
            rows.append(row)
        for kind, se in r["searches"].items():
            for e in se["evaluations"]:
                trace.append({"arm": s["name"], "tree": kind, **e})
        rec = pd.read_csv(w / f"{s['name']}_records.csv.gz")
        rec.insert(0, "arm", s["name"])
        gate_rows.append(rec)
        q = pd.read_csv(w / f"{s['name']}_queries_val.csv.gz")
        q.insert(0, "arm", s["name"])
        qs.append(q[["arm", "row", "tree", "near_boundary", "hit", "served", "top1", "dist_rel", "margin", "top3",
                     "cosine"]])
    if not rows:
        return []
    paths = []
    p = dirs["data"] / "step22_arms.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    paths.append(p)
    p = dirs["data"] / "step22_golden_trace.csv"
    pd.DataFrame(trace).to_csv(p, index=False)
    paths.append(p)
    p = dirs["data"] / "step22_threshold_evals.csv.gz"
    pd.concat(gate_rows).to_csv(p, index=False)
    paths.append(p)
    p = dirs["data"] / "step22_queries_val.csv.gz"
    pd.concat(qs).to_csv(p, index=False, float_format="%.4g")
    paths.append(p)
    p = dirs["data"] / "step22_arms.json"
    p.write_text(json.dumps({"conditions": conditions(config, {
        "selection_split": "val", "search_range": [SEARCH_LO, SEARCH_HI], "bootstrap": {"B": BOOT_B, "seed": BOOT_SEED},
        "latency": {"n_per_tree": LAT_N, "rounds": LAT_ROUNDS, "note": "gösterge; adım 19 protokolü uygulanmadı"},
        "step20_thresholds": STEP20_T}), "arms": full}, indent=1, ensure_ascii=False, default=float))
    paths.append(p)
    return paths


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler()])
    config = load_config()
    args = sys.argv[1:] or ["status"]
    cmd, names = args[0], args[1:]
    fh = logging.FileHandler(work_dir(config) / f"ablation_{cmd}.log")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger().addHandler(fh)
    if cmd == "status":
        status(config)
    elif cmd == "collect":
        for p in collect(config):
            print(p)
    elif cmd == "phase1":
        if os.environ.get("FASTXAI_CAFFEINATED") != "1":
            log.warning("caffeinate altında değil (uzun ölçüm: FASTXAI_CAFFEINATED=1 caffeinate -dimu ...)")
        ctx = Ctx(config)
        specs = [s for s in arm_specs() if not names or s["name"] in names]
        for s in specs:
            run_arm(ctx, s, force=bool(names) and os.environ.get("FASTXAI_FORCE") == "1")
            gc.collect()
        collect(config)
    else:
        raise SystemExit(f"Bilinmeyen komut: {cmd}")
