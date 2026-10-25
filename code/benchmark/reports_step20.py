"""Adım 20 rapor görselleri — YALNIZCA kayıtlı veriden (results/step20_esik_optimizasyonu/data/), ölçüm yapmaz.

  .venv/bin/python -m benchmark.generate_reports step20
Veri: benchmark/threshold_search.py.
"""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import (NEUTRAL, SERIES, TEXT, TEXT_2, apply_style, finish, plt, step_dirs, table, tr,
                                    tr_axis, tr_int)

STEP20 = "step20_esik_optimizasyonu"
TREES = ("accept", "reject")
TREE_LABEL = {"accept": "Onay ağacı", "reject": "Red ağacı"}
TREE_COLOR = {"accept": SERIES[0], "reject": SERIES[1]}

STEP20_DECISIONS = [
    ["Kayıp ne olsun?", "Hedefli kapsam: L(T) = −served_rate;\nher T'de kapı val'de yeniden seçilir",
     "Spec kaybı (Hata − İsabet) hit %99,7'de eşiği\nkapsam/tutarsızlık ödünleşimine bağlamıyor;\nK15 ile aynı ölçüt"],
    ["Eşik değişince indeks?", "İkisi de: ana deney yeniden kurar,\nek deney indeksi sabit tutar",
     "Sistemde kümeleme eşiği = 0,5·T (K14);\nek deney kazancın kaynağını ayırır"],
    ["Ağaç başına ayrı eşik mi?", "Ağaç başına (dual_threshold)", "Ağaçlar bağımsız (K15 deseni);\ntek ortak eşik ızgarada karşılaştırılır"],
    ["Sonuç nasıl uygulansın?", "Config'e elle; dynamic_threshold: false", "Kurulum hızlı ve belirlenimci (K15/K24 deseni);\ndinamik yol kodda ve testte"],
]
STEP20_BUGS = [      # ILERLEME.md → adım 20 raporu ile aynı
    ["Config'e yazılacak T (4 hane) ile\nkapının ölçüldüğü T (yuvarlanmamış)\nfarklıydı", "Kod incelemesi (tam ölçüm\nbaşladıktan 4 dk sonra)",
     "Config'teki kapı ölçülen indeksle\ntutmayabilirdi", "Yuvarlanmış T ayrıca değerlendirilir;\nölçüm baştan koşuldu"],
    ["Sonuç noktası 'memo(x) and cache[x]'\nile alınıyordu", "Kod incelemesi (kısa denemeden\nsonra)", "Kayıp 0 çıkarsa sonuç yerine\n0 dönerdi", "Ayrı iki satır"],
    ["Markdown tablolarında çok satırlı\nbaşlık tabloyu bozuyordu", "Adım 20 tablolarının\nkontrolü", "Adım 9–19'un 21 tablosu da\nbozuktu (PNG'ler doğru)",
     "report_style.table_md düzeltildi,\nbütün adımlar yeniden üretildi\n(PNG'ler bayt düzeyinde aynı)"],
]


def load20(d):
    f = d["data"]
    rep = json.loads((f / "step20_threshold.json").read_text())
    R = pd.read_csv(f / "step20_threshold_grid.csv")
    G = pd.read_csv(f / "step20_gate_curves.csv.gz")
    T = pd.read_csv(f / "step20_golden_trace.csv")
    BA = pd.read_csv(f / "step20_before_after.csv")
    return rep, R, G, T, BA


def cond20(rep) -> str:
    c = rep["conditions"]
    return (f"val: onay {tr_int(c['n_val']['accept'])}, red {tr_int(c['n_val']['reject'])} sorgu · d = {c['d']} · "
            f"kümeleme eşiği = {tr(c['clustering_threshold_scale'], 1)}·T · kapı hedefi: kritik tutarsızlık ≤ "
            f"%{tr(100 * c['margin_gate_target'], 0)} · golden aralığı [{tr(c['search_range'][0], 2)}; "
            f"{tr(c['search_range'][1], 2)}], tolerans {tr(c['tolerance'], 3)} · motor {c['engine']} · Apple M1, 8 GB")


def _pct(v, digits=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"%{tr(100 * v, digits)}"


def _t(v):
    return tr(v, 4) if abs(v * 100 - round(v * 100)) > 1e-9 else tr(v, 2)


def step20(dirs: dict | None = None) -> list:
    apply_style()
    d = dirs or step_dirs(STEP20)
    from benchmark.report_style import REPO_ROOT
    try:
        SRC = f"Kaynak: {d['data'].resolve().relative_to(REPO_ROOT.resolve()).as_posix()}/"
    except ValueError:
        SRC = f"Kaynak: {d['data'].as_posix()}/"
    rep, R, G, TR, BA = load20(d)
    c = rep["conditions"]
    cond = cond20(rep)
    lo, hi = c["search_range"]
    start = c["start_t_norm"]
    sel = rep["selected"]
    target = c["margin_gate_target"]
    grid = R[R.tag == "grid"].sort_values("t_norm")
    fgrid = R[R.tag == "fixed_grid"].sort_values("t_norm")
    out = []

    # F1 — kayıp eğrisi + golden-section'ın denediği noktalar (ağaç başına)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, kind in zip(axes, TREES):
        g = grid[grid.tree == kind]
        ax.axvspan(lo, hi, facecolor="#e3eefb", edgecolor="#9ec5f4", lw=0.8, label="golden-section arama aralığı")
        ax.plot(g.t_norm, 100 * g.served_rate, color=TREE_COLOR[kind], marker="o", ms=3.5, lw=1.6,
                label="ızgara (her T'de indeks + kapı yeniden)")
        tr_k = TR[(TR["mode"] == "rebuild") & (TR.tree == kind)].sort_values("eval_index")
        ax.scatter(tr_k.x, 100 * tr_k.served_rate, s=26, facecolor="white", edgecolor=TEXT, lw=1, zorder=4,
                   label=f"golden-section'ın denediği {len(tr_k)} nokta")
        for e in tr_k.itertuples():
            if e.eval_index < 4:
                ax.annotate(str(e.eval_index + 1), (e.x, 100 * e.served_rate), xytext=(4, 5), textcoords="offset points",
                            fontsize=7.5, color=TEXT_2)
        s = sel[kind]
        ax.axvline(s["t_norm"], color=TEXT, lw=1, ls="--")
        ax.annotate(f"seçilen T = {_t(s['t_norm'])}\nkapı {tr(s['gate'], 2)} · kapsam {_pct(s['served_rate'])}",
                    (s["t_norm"], 100 * s["served_rate"]), xytext=(18, 14), textcoords="offset points", fontsize=8,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5),
                    arrowprops=dict(arrowstyle="->", color=TEXT_2, lw=0.9))
        ax.axvline(start, color=NEUTRAL, lw=1, ls=":")
        y0 = g[np.isclose(g.t_norm, start)].served_rate
        if len(y0):
            ax.text(start, 2, f" önceki T = {tr(start, 2)}\n kapsam {_pct(float(y0.iloc[0]))}", fontsize=7.5, color=TEXT_2)
        ax.set_xlabel("Eşik T (t_norm; gerçek eşik = T·√d)")
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        tr_axis(ax, "x")
        tr_axis(ax, "y", suffix="")
        ax.set_ylim(0, max(100 * grid.served_rate.max() * 1.25, 10))
    axes[0].set_ylabel(f"Sunulan oran (%), kritik tutarsızlık ≤ %{tr(100 * target, 0)}")
    axes[0].legend(loc="upper right", fontsize=7.5)
    p = d["figures"] / "F1_kayip_egrisi.png"
    finish(fig, p, "Aynı doğrulukta en çok kapsamı veren eşik: kayıp eğrisi ve golden-section",
           cond, SRC + "step20_threshold_grid.csv, step20_golden_trace.csv")
    out.append(p)

    # F2 — golden-section'ın yakınsaması: denenen nokta ve aralık genişliği
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    for kind in TREES:
        tr_k = TR[(TR["mode"] == "rebuild") & (TR.tree == kind)].sort_values("eval_index")
        axes[0].plot(tr_k.eval_index + 1, tr_k.x, marker="o", ms=4, color=TREE_COLOR[kind], lw=1.4,
                     label=f"{TREE_LABEL[kind]} → T = {_t(sel[kind]['t_norm'])}")
        if kind == TREES[0]:      # aralık genişliği kayıptan bağımsız: iki ağaçta birebir aynı (aynı başlangıç aralığı)
            axes[1].plot(tr_k.eval_index + 1, tr_k.b - tr_k.a, marker="o", ms=4, color=TEXT_2, lw=1.4,
                         label="iki ağaçta aynı (her adımda × 0,618)")
    axes[0].set_xlabel("Değerlendirme sırası")
    axes[0].set_ylabel("Denenen eşik T")
    axes[0].legend(loc="upper right", fontsize=8)
    tr_axis(axes[0])
    axes[1].axhline(c["tolerance"], color=NEUTRAL, ls="--", lw=1, label=f"tolerans {tr(c['tolerance'], 3)}")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("Değerlendirme sırası")
    axes[1].set_ylabel("Arama aralığının genişliği (b − a, log)")
    axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr(v, 3)))
    axes[1].legend(loc="upper right", fontsize=8)
    srch = rep["searches"]
    p = d["figures"] / "F2_golden_yakinsama.png"
    finish(fig, p, "Golden-section kaç adımda yakınsadı?",
           f"onay: {srch['rebuild_accept']['n_iterations']} iterasyon, {srch['rebuild_accept']['n_index_builds']} indeks "
           f"kurulumu ({tr(srch['rebuild_accept']['seconds'] / 60, 1)} dk); red: {srch['rebuild_reject']['n_iterations']} "
           f"iterasyon, {srch['rebuild_reject']['n_index_builds']} kurulum ({tr(srch['rebuild_reject']['seconds'] / 60, 1)} dk) · "
           f"her iterasyonda aralık 0,618 katına iner · " + cond, SRC + "step20_golden_trace.csv")
    out.append(p)

    # F3 — eşiğin bileşenlere etkisi: hit, seçilen kapı, hit'lerde top-1, centroid–karar tutarlılığı
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.4), sharex=True)
    panels = [("hit_rate", "Hit oranı (%)", 100), ("gate", "Seçilen marj kapısı g", 1),
              ("top1_hit", "Hit'lerde top-1 isabet (%, kapısız)", 100),
              ("centroid_decision_consistent_share", "Centroid–karar tutarlılığı (%)", 100)]
    for ax, (col, lab, k) in zip(axes.flat, panels):
        for kind in TREES:
            g = grid[grid.tree == kind]
            ax.plot(g.t_norm, k * g[col], color=TREE_COLOR[kind], marker="o", ms=3, lw=1.5, label=TREE_LABEL[kind])
            ax.axvline(sel[kind]["t_norm"], color=TREE_COLOR[kind], lw=0.9, ls="--")
        ax.set_ylabel(lab)
        tr_axis(ax)
        tr_axis(ax, "x")
    for ax in axes[1]:
        ax.set_xlabel("Eşik T (t_norm)")
    axes[0, 0].legend(loc="lower right", fontsize=8)
    p = d["figures"] / "F3_esik_bilesenleri.png"
    finish(fig, p, "Eşik neyi değiştiriyor? Hit, kapı, isabet ve tutarlılık",
           "Kesikli çizgiler: ağaç başına seçilen eşik · kapı eğrisindeki boşluk: o eşikte hedef hiçbir kapıyla "
           "sağlanamıyor (kapsam 0) · " + cond, SRC + "step20_threshold_grid.csv")
    out.append(p)

    # F4 — yeniden kurarak ↔ indeks sabit: kazancın kaynağı
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, kind in zip(axes, TREES):
        g, f = grid[grid.tree == kind], fgrid[fgrid.tree == kind]
        ax.plot(g.t_norm, 100 * g.served_rate, color=TREE_COLOR[kind], marker="o", ms=3, lw=1.6,
                label="her T'de indeks yeniden kurulur (kümeleme eşiği 0,5·T)")
        ax.plot(f.t_norm, 100 * f.served_rate, color=NEUTRAL, marker="s", ms=3, lw=1.4, ls="--",
                label=f"indeks sabit (T = {tr(start, 2)} ile kurulu), yalnızca sorgu eşiği değişir")
        ax.axvline(start, color=NEUTRAL, lw=0.8, ls=":")
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        ax.set_xlabel("Eşik T (t_norm)")
        tr_axis(ax, "x")
        tr_axis(ax)
    axes[0].set_ylabel(f"Sunulan oran (%), kritik tutarsızlık ≤ %{tr(100 * target, 0)}")
    axes[1].legend(loc="lower right", fontsize=7.5)
    p = d["figures"] / "F4_sabit_indeks.png"
    finish(fig, p, "Kazanç sorgu eşiğinden mi, küçülen kümelerden mi geliyor?", cond,
           SRC + "step20_threshold_grid.csv (tag = grid / fixed_grid)")
    out.append(p)

    # F5 — spec kaybı ↔ hedefli kapsam kaybı (ızgarada, min–max normalize)
    sp = c["spec_loss"]
    spec_best = {}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    for ax, kind in zip(axes, TREES):
        g = grid[grid.tree == kind].copy()
        nz = lambda s: (s - s.min()) / (s.max() - s.min()) if s.max() > s.min() else s * 0  # noqa: E731
        g["spec"] = sp["w1"] * nz(g.rmse_hit) - sp["w2"] * nz(g.hit_rate)
        g["ours"] = -g.served_rate
        for col, lab, color, ls in (("ours", "hedefli kapsam: −served (seçim)", TREE_COLOR[kind], "-"),
                                    ("spec", f"spec: {tr(sp['w1'], 1)}·RMSE − {tr(sp['w2'], 1)}·hit (karşılaştırma)",
                                     NEUTRAL, "--")):
            v = nz(g[col])
            ax.plot(g.t_norm, v, color=color, ls=ls, marker="o", ms=3, lw=1.5, label=lab)
            i = g[col].idxmin()
            ax.scatter([g.t_norm[i]], [v[i]], s=90, facecolor="none", edgecolor=color, lw=1.6, zorder=4)
        spec_best[kind] = float(g.t_norm[g.spec.idxmin()])
        ax.set_title(f"{TREE_LABEL[kind]} — en küçük: hedefli T = {_t(float(g.t_norm[g.ours.idxmin()]))}, "
                     f"spec T = {_t(spec_best[kind])}", loc="left", fontsize=9.5)
        ax.set_xlabel("Eşik T (t_norm)")
        tr_axis(ax, "x")
        tr_axis(ax)
    axes[0].set_ylabel("Kayıp (ızgarada 0–1'e ölçeklenmiş)")
    axes[1].legend(loc="upper right", fontsize=7.5)
    p = d["figures"] / "F5_spec_kaybi.png"
    finish(fig, p, "Spec'in kaybı hangi eşiği seçerdi?",
           "Spec kaybı: RMSE ve hit oranı ızgarada 0–1'e ölçeklenip eşit ağırlıkla; seçimde kullanılmadı · " + cond,
           SRC + "step20_threshold_grid.csv")
    out.append(p)

    # F6 — kapsam ↔ kritik tutarsızlık eğrileri, birkaç eşik için
    gc = G[G.tag == "grid"]
    ts_all = sorted(gc.t_norm.unique())
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, kind in zip(axes, TREES):
        near = min(ts_all, key=lambda t: abs(t - sel[kind]["t_norm"]))
        picks = sorted({min(ts_all, key=lambda t: abs(t - v)) for v in (0.03, 0.05, near, start, 0.25, 0.30)})
        cmap = plt.get_cmap("viridis")
        for i, t in enumerate(picks):
            q = gc[(gc.tree == kind) & np.isclose(gc.t_norm, t)].dropna(subset=["critical_discrepancy"])
            lw = 2.6 if t == near else 1.3
            ax.plot(100 * q.served_rate, 100 * q.critical_discrepancy, color=cmap(i / max(1, len(picks) - 1)), lw=lw,
                    label=f"T = {_t(t)}" + (" (seçilene en yakın ızgara noktası)" if t == near else
                                            " (önceki)" if np.isclose(t, start) else ""))
        ax.axhline(100 * target, color=NEUTRAL, ls="--", lw=1)
        ax.text(1, 100 * target + 0.6, f"hedef %{tr(100 * target, 0)}", fontsize=8, color=TEXT_2)
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        ax.set_xlabel("Sunulan oran (%) — kapı g gevşedikçe sağa")
        ax.set_ylim(0, 45)
        tr_axis(ax, "x")
        tr_axis(ax)
        ax.legend(loc="lower right", fontsize=7.5)
    axes[0].set_ylabel("Sunulanlarda kritik tutarsızlık (%)")
    p = d["figures"] / "F6_kapsam_tutarsizlik.png"
    finish(fig, p, "Her eşikte kapı eğrisi: hedef çizgisinin altında ne kadar kapsam kalıyor?", cond,
           SRC + "step20_gate_curves.csv.gz")
    out.append(p)

    # F7 — önce ↔ sonra (val seçim, test rapor)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    groups = [("val", "accept"), ("val", "reject"), ("val", "overall"), ("test", "accept"), ("test", "reject"),
              ("test", "overall")]
    glab = {"accept": "onay", "reject": "red", "overall": "toplam"}
    x = np.arange(len(groups))
    w = 0.38
    for ax, col, lab in ((axes[0], "served_rate", "Sunulan oran (%)"),
                         (axes[1], "critical_discrepancy", "Sunulanlarda kritik tutarsızlık (%)")):
        for j, (cfg, name, color) in enumerate((("before", f"önce (T = {tr(start, 2)}, kapı 0,63 / 0,75)", NEUTRAL),
                                                ("after", "sonra (seçilen T ve kapılar)", SERIES[0]))):
            vals = [100 * BA[(BA.config == cfg) & (BA.split == s) & (BA.tree == t)][col].iloc[0] for s, t in groups]
            ax.bar(x + (j - 0.5) * w, vals, w, color=color, edgecolor="white", lw=1.2, label=name)
            for xi, v in zip(x, vals):
                ax.text(xi + (j - 0.5) * w, v + 0.8, tr(v, 1), ha="center", fontsize=7.5, color=TEXT,
                        bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
        ax.set_xticks(x, [f"{s}\n{glab[t]}" for s, t in groups])
        ax.axvline(2.5, color=NEUTRAL, lw=0.8)
        ax.set_ylabel(lab)
        tr_axis(ax)
    axes[1].axhline(100 * target, color=TEXT_2, ls="--", lw=1)
    axes[1].set_ylim(0, 40)
    axes[0].set_ylim(0, 100)
    axes[0].legend(loc="upper left", fontsize=8)
    p = d["figures"] / "F7_once_sonra.png"
    finish(fig, p, "Seçilen eşiklerle sistem: val'de seçildi, test'te aynı doğruluk tutuyor mu?",
           "Kapılar val'de seçildi; test yalnızca ölçüldü · " + cond, SRC + "step20_before_after.csv")
    out.append(p)

    # F8 — ortak eşik ↔ ağaç başına eşik
    common = grid.groupby("t_norm").agg(n_served=("n_served", "sum"), n_queries=("n_queries", "sum")).reset_index()
    common["served"] = common.n_served / common.n_queries
    cs = rep["grid_summary"]["common_threshold"]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(common.t_norm, 100 * common.served, color=SERIES[2], marker="o", ms=3.5, lw=1.6,
            label="tek ortak eşik (iki ağaç aynı T; kapılar ağaç başına)")
    ax.axhline(100 * cs["per_tree_selection_served_rate"], color=SERIES[0], lw=1.4, ls="--",
               label=f"ağaç başına eşik (golden-section): %{tr(100 * cs['per_tree_selection_served_rate'])}")
    ax.scatter([cs["best_t_norm"]], [100 * cs["served_rate"]], s=90, facecolor="none", edgecolor=SERIES[2], lw=1.6, zorder=4)
    ax.annotate(f"ortak eşiğin en iyisi: T = {_t(cs['best_t_norm'])}, %{tr(100 * cs['served_rate'])}",
                (cs["best_t_norm"], 100 * cs["served_rate"]), xytext=(-175, 40), textcoords="offset points", fontsize=8,
                arrowprops=dict(arrowstyle="->", color=TEXT_2, lw=0.9))
    ax.set_xlabel("Eşik T (t_norm)")
    ax.set_ylabel("Toplam sunulan oran (%), val")
    ax.set_ylim(0, 100 * max(common.served.max(), cs["per_tree_selection_served_rate"]) * 1.25)
    tr_axis(ax, "x")
    tr_axis(ax)
    ax.legend(loc="upper right", fontsize=8)
    p = d["figures"] / "F8_ortak_esik.png"
    finish(fig, p, "Ağaç başına eşik, tek ortak eşikten ne kadar fazla kapsam veriyor?", cond,
           SRC + "step20_threshold_grid.csv")
    out.append(p)

    # F9 — maliyet: centroid sayısı, bellek, kurulum süresi
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for kind in TREES:
        g = grid[grid.tree == kind]
        for ax, col, k in ((axes[0], "n_centroids", 1e-3), (axes[1], "memory_mb", 1), (axes[2], "build_seconds", 1)):
            ax.plot(g.t_norm, k * g[col], color=TREE_COLOR[kind], marker="o", ms=3, lw=1.5, label=TREE_LABEL[kind])
            ax.axvline(sel[kind]["t_norm"], color=TREE_COLOR[kind], lw=0.9, ls="--")
    pts = c["n_index_points"]
    for kind in TREES:
        axes[0].axhline(pts[kind] / 1e3, color=TREE_COLOR[kind], lw=0.8, ls=":")
    axes[0].text(grid.t_norm.max(), pts["accept"] / 1e3, "indeks noktası sayısı (sıkıştırmasız)", fontsize=7.5,
                 color=TEXT_2, ha="right", va="bottom")
    for ax, lab in zip(axes, ("Centroid sayısı (bin)", "Bellek (MB): centroid + SHAP", "Kurulum süresi (sn)")):
        ax.set_ylabel(lab)
        ax.set_xlabel("Eşik T (t_norm)")
        tr_axis(ax)
        tr_axis(ax, "x")
    axes[1].legend(loc="upper right", fontsize=8)
    p = d["figures"] / "F9_maliyet.png"
    finish(fig, p, "Küçük eşiğin bedeli: centroid sayısı, bellek ve kurulum süresi",
           "Kesikli çizgiler: seçilen eşikler · kurulum süresi tek ölçüm, arka plan yükü denetlenmedi (doğruluk deneyi) · "
           + cond, SRC + "step20_threshold_grid.csv")
    out.append(p)

    # ------------------------------------------------------------------ tablolar
    gs = rep["grid_summary"]
    rows = []
    for kind in TREES:
        s, srch, gb = sel[kind], rep["searches"][f"rebuild_{kind}"], gs[f"rebuild_{kind}"]
        rows.append([TREE_LABEL[kind], f"[{tr(lo, 2)}; {tr(hi, 2)}]", _t(s["t_norm"]),
                     f"{srch['n_iterations']} / {srch['n_index_builds']}", tr(s["gate"], 2), _pct(s["served_rate"]),
                     _pct(s["critical_discrepancy"]), f"{_t(gb['best_t_norm'])} ({_pct(gb['best_served_rate'])})",
                     f"{tr(100 * (s['served_rate'] - gb['best_served_rate']), 2)} puan",
                     "evet" if srch["python_fallback_parity"] else "HAYIR"])
    out += table(rows, ["Ağaç", "Arama\naralığı", "Seçilen T", "İterasyon /\nkurulum", "Kapı g", "Kapsam\n(val)",
                        "Kritik tutars.\n(val)", "Izgaranın en iyisi\n(T, kapsam)", "Fark\n(golden − ızgara)",
                        "Python yedeği\naynı sonuç"], d,
                 "T1_secim", "Golden-section ile seçilen eşikler (val) ve ızgara sağlaması", cond,
                 col_widths=[1.1, 1.1, 0.9, 1.0, 0.7, 0.8, 1.0, 1.7, 1.5, 1.1], align=["left"] * 2 + ["right"] * 8)

    show = [t for t in sorted(grid.t_norm.unique()) if round(t * 100) % 2 == 0 or np.isclose(t, start)]
    rows = []
    for t in show:
        r = [_t(t)]
        for kind in TREES:
            q = grid[(grid.tree == kind) & np.isclose(grid.t_norm, t)].iloc[0]
            r += [tr_int(int(q.n_centroids)), _pct(q.hit_rate), tr(q.gate, 2) if not np.isnan(q.gate) else "—",
                  _pct(q.served_rate)]
        rows.append(r)
    hl = [i for i, t in enumerate(show) if np.isclose(t, start)]
    out += table(rows, ["T", "Onay:\ncentroid", "hit", "kapı", "kapsam", "Red:\ncentroid", "hit", "kapı", "kapsam"], d,
                 "T2_izgara", "Eşik ızgarası (yeniden kurarak, val): her T'de kapı yeniden seçildi", cond,
                 col_widths=[0.7, 1.0, 0.8, 0.7, 0.9, 1.0, 0.8, 0.7, 0.9], align=["left"] + ["right"] * 8,
                 highlight_rows=hl)

    rows = []
    for split in ("val", "test"):
        for kind in TREES + ("overall",):
            b = BA[(BA.config == "before") & (BA.split == split) & (BA.tree == kind)].iloc[0]
            a = BA[(BA.config == "after") & (BA.split == split) & (BA.tree == kind)].iloc[0]
            lab = TREE_LABEL.get(kind, "Toplam")
            tcell = (f"{tr(b.t_norm, 2)} → {_t(a.t_norm)}" if kind != "overall" else "")
            gcell = (f"{tr(b.gate, 2)} → {tr(a.gate, 2)}" if kind != "overall" else "")
            rows.append([split, lab, tcell, gcell, f"{_pct(b.served_rate)} → {_pct(a.served_rate)}",
                         f"{_pct(b.critical_discrepancy)} → {_pct(a.critical_discrepancy)}",
                         f"{_pct(b.hit_rate)} → {_pct(a.hit_rate)}",
                         f"{tr_int(int(b.n_centroids))} → {tr_int(int(a.n_centroids))}" if kind != "overall" else ""])
    out += table(rows, ["Küme", "Ağaç", "Eşik T", "Kapı g", "Kapsam", "Kritik tutarsızlık", "Hit", "Centroid"], d,
                 "T3_once_sonra", "Önce ↔ sonra: val (seçim) ve test (yalnızca rapor)",
                 "Kapılar val'de seçildi; test kümesi hiçbir seçime girmedi · " + cond,
                 col_widths=[0.6, 1.0, 1.2, 1.1, 1.5, 1.6, 1.4, 1.5], align=["left"] * 2 + ["right"] * 6)

    cs = gs["common_threshold"]
    rows = [["Ağaç başına eşik (golden-section)", f"onay {_t(sel['accept']['t_norm'])} · red {_t(sel['reject']['t_norm'])}",
             _pct(cs["per_tree_selection_served_rate"])],
            ["Tek ortak eşik (ızgaranın en iyisi)", _t(cs["best_t_norm"]), _pct(cs["served_rate"])],
            [f"Önceki ortak eşik", tr(start, 2), _pct(float(BA[(BA.config == "before") & (BA.split == "val")
                                                               & (BA.tree == "overall")].served_rate.iloc[0]))]]
    out += table(rows, ["Yapılandırma", "Eşik", "Toplam kapsam (val)"], d, "T4_ortak_esik",
                 "Ağaç başına eşik ↔ tek ortak eşik (kapılar her durumda ağaç başına)", cond,
                 col_widths=[2.8, 2.4, 1.6], align=["left", "left", "right"])

    rows = []
    for kind in TREES:
        g = grid[grid.tree == kind]
        q = g[np.isclose(g.t_norm, spec_best[kind])].iloc[0]
        rows.append([TREE_LABEL[kind], _t(spec_best[kind]), _pct(q.hit_rate), tr(q.rmse_hit, 4), _pct(q.served_rate),
                     _t(sel[kind]["t_norm"]), _pct(sel[kind]["served_rate"])])
    out += table(rows, ["Ağaç", "Spec kaybının\nseçtiği T", "hit", "RMSE\n(hit'lerde)", "o T'de kapsam\n(hedefli kapı)",
                        "Hedefli kaybın\nseçtiği T", "Kapsam"], d, "T5_spec_kaybi",
                 "Spec kaybı (w1·RMSE − w2·hit) ↔ hedefli kapsam kaybı (ızgarada)",
                 "Spec kaybı seçimde kullanılmadı (kullanıcı kararı); bileşenler ızgarada 0–1'e ölçeklendi · " + cond,
                 col_widths=[1.2, 1.2, 0.8, 1.0, 1.4, 1.3, 0.9], align=["left"] + ["right"] * 6)

    rows = []
    for kind in TREES:
        r_, f_ = gs[f"rebuild_{kind}"], gs[f"fixed_index_{kind}"]
        fs = rep["searches"][f"fixed_{kind}"]["final"]
        rows.append([TREE_LABEL[kind], f"{_t(r_['best_t_norm'])} · {_pct(r_['best_served_rate'])}",
                     f"{_t(f_['best_t_norm'])} · {_pct(f_['best_served_rate'])}",
                     f"{_t(fs['t_norm'])} · {_pct(fs['served_rate'])}",
                     f"{r_['n_local_maxima']} / {f_['n_local_maxima']}"])
    out += table(rows, ["Ağaç", "Yeniden kurarak:\nızgaranın en iyisi", "İndeks sabit:\nızgaranın en iyisi",
                        "İndeks sabit:\ngolden-section", "Izgarada yerel tepe\n(yeniden / sabit)"], d,
                 "T6_sabit_indeks", "Yeniden kurma ↔ sabit indeks: kazancın kaynağı ve tek-modluluk", cond,
                 col_widths=[1.2, 1.7, 1.7, 1.7, 1.7], align=["left"] + ["right"] * 4)

    out += table(STEP20_DECISIONS, ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T7_kararlar",
                 "Adım 20 kararları (ILERLEME.md → K25)", col_widths=[1.8, 3.0, 3.6], align=["left"] * 3)
    out += _extra_tables(d, rep, BA, cond)
    if STEP20_BUGS:
        out += table(STEP20_BUGS, ["Hata / sorun", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T8_hata_kaydi",
                     "Adım 20'de bulunan ve düzeltilen sorunlar", col_widths=[2.8, 2.0, 2.0, 2.4], align=["left"] * 4)
    _readme20(d, rep)
    if dirs is None:
        from benchmark.generate_reports import _results_index
        _results_index()
    return out


def _ci(k: int, n: int) -> tuple[float, float]:
    """Clopper–Pearson %95 güven aralığı (binom)."""
    from scipy.stats import beta
    lo = beta.ppf(0.025, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return float(lo), float(hi)


ENG_SHORT = {"cpp_custom": "C++", "scipy": "scipy (sözleşmeli)", "python_pure": "Saf Python"}


def _extra_tables(d, rep, BA, cond) -> list:
    """T9 güven aralıkları; T10 dinamik yol denetimi; T11 + F10 motor tekrarı (verileri varsa)."""
    from benchmark.report_style import RESULTS_DIR
    out = []
    target = rep["conditions"]["margin_gate_target"]
    rows = []
    for split in ("val", "test"):
        for kind in TREES + ("overall",):
            cells = [split, TREE_LABEL.get(kind, "Toplam")]
            for cfg in ("before", "after"):
                r = BA[(BA.config == cfg) & (BA.split == split) & (BA.tree == kind)].iloc[0]
                k = int(round(r.critical_discrepancy * r.n_served))
                lo, hi = _ci(k, int(r.n_served))
                slo, shi = _ci(int(r.n_served), int(r.n_queries))
                cells += [f"{_pct(r.served_rate)} [{tr(100 * slo, 1)}; {tr(100 * shi, 1)}]",
                          f"{_pct(r.critical_discrepancy)} [{tr(100 * lo, 1)}; {tr(100 * hi, 1)}]"
                          + (" ▲" if lo > target else "")]
            rows.append(cells)
    out += table(rows, ["Küme", "Ağaç", "Önce: kapsam [%95 GA]", "Önce: kritik tutarsızlık", "Sonra: kapsam",
                        "Sonra: kritik tutarsızlık"], d, "T9_guven_araliklari",
                 "Kapsam ve kritik tutarsızlık: %95 güven aralıkları (Clopper–Pearson)",
                 f"▲: aralığın tamamı hedefin (%{tr(100 * target, 0)}) üstünde · " + cond,
                 col_widths=[0.6, 1.0, 1.8, 1.9, 1.8, 1.9], align=["left"] * 2 + ["right"] * 4)

    f = d["data"] / "step20_dynamic_check.json"
    if f.exists():
        dc = json.loads(f.read_text())
        rows = [[TREE_LABEL[k], _t(dc["measurement"][k]["golden_x"]), _t(dc["dynamic_selection"]["threshold_normalized"][k]),
                 f"{tr(dc['measurement'][k]['golden_x_gate'], 2)} / {tr(dc['dynamic_selection']['margin_gate'][k], 2)}",
                 f"{_pct(dc['measurement'][k]['golden_x_served_rate'], 2)} / {_pct(dc['router_val_served_rate'][k], 2)}",
                 "evet" if dc["same_threshold"][k] and dc["same_gate"][k] and dc["same_served_rate"][k] else "HAYIR"]
                for k in TREES]
        out += table(rows, ["Ağaç", "Ölçüm:\ngolden T", "dynamic_threshold:\nT", "Kapı\n(ölçüm / dinamik)",
                            "val kapsamı\n(ölçüm / dinamik)", "Bit düzeyinde\naynı"], d, "T10_dinamik_yol",
                     "dynamic_threshold: true yolu (kurulum içinden) ölçümle aynı sonucu veriyor mu?",
                     "index_builder.build → golden-section (C++) → seçim config'e bellekte → router; indeks diske yazılmadı · "
                     "benchmark.threshold_search dynamic_check", col_widths=[1.1, 1.1, 1.4, 1.3, 1.6, 1.1],
                     align=["left"] + ["right"] * 5)

    old_f = RESULTS_DIR / "step19_motor_karsilastirma" / "data" / "step19_engines.json"
    new_f = d["base"] / "motor_tekrari" / "data" / "step19_engines.json"
    if old_f.exists() and new_f.exists():
        old, new = json.loads(old_f.read_text()), json.loads(new_f.read_text())
        rows = []
        for e in ("cpp_custom", "scipy", "python_pure"):
            bo, bn = old["selection"]["best_leaf_per_engine"][e], new["selection"]["best_leaf_per_engine"][e]
            n_ = lambda v: tr_int(int(round(v))) if v >= 1000 else tr(v, 1)  # noqa: E731
            rows.append([ENG_SHORT[e], f"{bo['leaf_size']} → {bn['leaf_size']}", f"{n_(bo['p50'])} → {n_(bn['p50'])}",
                         f"{n_(bo['p99'])} → {n_(bn['p99'])}", f"{tr(bn['p50'] / bo['p50'], 2)}×"])
        nc_o, nc_n = old["conditions"]["n_centroids"], new["conditions"]["n_centroids"]
        out += table(rows, ["Motor", "En iyi leaf_size\n(adım 19 → yeni)", "val tekil p50 (µs)", "val tekil p99 (µs)",
                            "p50 oranı\n(yeni / eski)"], d, "T11_motor_tekrari",
                     f"K24 tekrarı: yeni indeksle motor seçimi — {ENG_SHORT[old['selection']['winner']]} "
                     f"(leaf {old['selection']['leaf_size']}) → {ENG_SHORT[new['selection']['winner']]} "
                     f"(leaf {new['selection']['leaf_size']})",
                     f"centroid onay {tr_int(nc_o['accept'])} → {tr_int(nc_n['accept'])}, red {tr_int(nc_o['reject'])} → "
                     f"{tr_int(nc_n['reject'])} · aynı ölçüm protokolü (adım 19) · ayrıntı: motor_tekrari/",
                     col_widths=[1.4, 1.5, 1.5, 1.5, 1.2], align=["left"] + ["right"] * 4)
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
        for ax, (lab, R_) in zip(axes, (("adım 19 indeksi (T = 0,15)", old), ("adım 20 indeksi", new))):
            for e, color in (("cpp_custom", SERIES[0]), ("scipy", SERIES[1])):
                ks = sorted((k for k in R_["single_val"] if k.split("/")[0] == e), key=lambda k: int(k.split("/")[1]))
                ax.plot([int(k.split("/")[1]) for k in ks], [R_["single_val"][k]["pooled"]["p50"] for k in ks],
                        marker="o", ms=4, color=color, lw=1.6, label=ENG_SHORT[e])
            ax.set_xscale("log", base=2)
            ax.set_xticks(R_["conditions"]["leaf_grid"], [str(v) for v in R_["conditions"]["leaf_grid"]])
            ax.set_xlabel("leaf_size")
            ax.set_title(lab, loc="left", fontsize=10)
            tr_axis(ax)
        ymax = max(ax.get_ylim()[1] for ax in axes)
        for ax in axes:
            ax.set_ylim(0, ymax)
        axes[0].set_ylabel("val tekil sorgu p50 (µs), iki ağaç")
        axes[0].legend(loc="upper right", fontsize=8)
        p = d["figures"] / "F10_motor_tekrari.png"
        finish(fig, p, "Büyüyen indeks motor seçimini değiştirdi mi? (K24 tekrarı)",
               f"centroid onay {tr_int(nc_o['accept'])} → {tr_int(nc_n['accept'])}, red {tr_int(nc_o['reject'])} → "
               f"{tr_int(nc_n['reject'])} · saf Python ölçekten dolayı gösterilmedi (T11'de) · Apple M1, 8 GB",
               "Kaynak: results/step19_motor_karsilastirma/data/ ve results/step20_esik_optimizasyonu/motor_tekrari/data/")
        out.append(p)
    return out


def _readme20(d, rep):
    sel = rep["selected"]
    txt = f"""# Adım 20 — Golden-section eşik optimizasyonu (C++): rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.threshold_search` (ölçüm, ~45 dk) ve
`.venv/bin/python -m benchmark.generate_reports step20` (yalnızca görseller). Koşullar: {cond20(rep)}.
**Seçim (val):** onay T = {_t(sel['accept']['t_norm'])} (kapı {tr(sel['accept']['gate'], 2)}), red
T = {_t(sel['reject']['t_norm'])} (kapı {tr(sel['reject']['gate'], 2)}) → `config.yaml` (kdtree.dual_threshold,
threshold_normalized_accept/reject; cache.margin_gate_accept/reject). Kısa rapor:
[ILERLEME.md → Adım 20](../../mdDosyalari/ILERLEME.md), kararlar: K25.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_kayip_egrisi.png` | Eşik ↔ kapsam (aynı doğrulukta), ızgara ve golden-section'ın denediği noktalar | Ana sonuç |
| `F2_golden_yakinsama.png` | Denenen eşik ve aralık genişliği ↔ değerlendirme sırası | Yöntem |
| `F3_esik_bilesenleri.png` | Eşik ↔ hit, seçilen kapı, hit'lerde top-1, centroid–karar tutarlılığı | Mekanizma |
| `F4_sabit_indeks.png` | Yeniden kurma ↔ sabit indeks: kazancın kaynağı | Mekanizma |
| `F5_spec_kaybi.png` | Spec kaybı ↔ hedefli kapsam kaybı ve seçtikleri eşikler | Kayıp tanımının gerekçesi |
| `F6_kapsam_tutarsizlik.png` | Birkaç eşikte kapı eğrisi (kapsam ↔ kritik tutarsızlık) | Mekanizma |
| `F7_once_sonra.png` | Önce ↔ sonra, val ve test (kapsam, kritik tutarsızlık) | Ana sonuç |
| `F8_ortak_esik.png` | Ağaç başına eşik ↔ tek ortak eşik | Tasarım kararı |
| `F9_maliyet.png` | Eşik ↔ centroid sayısı, bellek, kurulum süresi | Maliyet |
| `F10_motor_tekrari.png` | leaf_size ↔ tekil p50, eski ve yeni indeks (K24 tekrarı) | Motor seçiminin sağlaması |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_secim` | Ağaç başına seçilen eşik, iterasyon, kapı, kapsam; ızgaranın en iyisiyle fark; Python yedeği paritesi |
| `T2_izgara` | Eşik ızgarası: centroid, hit, kapı, kapsam (iki ağaç) |
| `T3_once_sonra` | Önce ↔ sonra: val ve test |
| `T4_ortak_esik` | Ağaç başına ↔ ortak eşik |
| `T5_spec_kaybi` | Spec kaybının seçeceği eşik ↔ hedefli kayıp |
| `T6_sabit_indeks` | Yeniden kurma ↔ sabit indeks; ızgarada yerel tepe sayısı (tek-modluluk) |
| `T7_kararlar` | Adım 20 kararları |
| `T8_hata_kaydi` | Adım 20'de bulunan ve düzeltilen sorunlar |
| `T9_guven_araliklari` | Kapsam ve kritik tutarsızlık, %95 güven aralıklarıyla (önce ↔ sonra, val ve test) |
| `T10_dinamik_yol` | `dynamic_threshold: true` yolu ölçümle aynı sonucu veriyor mu? |
| `T11_motor_tekrari` | K24 tekrarı: yeni indeksle motor seçimi (adım 19 ↔ yeni) |

`motor_tekrari/` alt klasörü: adım 19'un motor ölçümü yeni indeksle (kendi `data/`, `figures/`, `tables/`, README'si).

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step20_threshold_grid.csv` | Her kayıp değerlendirmesi × ağaç: deney (`tag`: grid / golden / fixed_grid / fixed_golden), T, centroid, hit, kapı, kapsam, tutarsızlık, RMSE, süre, bellek |
| `step20_gate_curves.csv.gz` | Her değerlendirmede kapı ızgarası (g → kapsam, tutarsızlık) |
| `step20_golden_trace.csv` | Golden-section'ın her değerlendirmesi: sıra, iterasyon, T, kayıp, aralık [a, b] |
| `step20_before_after.csv` | Önce ↔ sonra, val ve test, ağaç ve toplam |
| `step20_threshold.json` | Özet, aramalar, ızgara özetleri, seçim, config değerleri ve koşullar (git commit, derleyici) |
| `step20_dynamic_check.json` | `dynamic_threshold` yolunun gerçek veride denetimi (`threshold_search dynamic_check`) |
"""
    (d["base"] / "README.md").write_text(txt, encoding="utf-8")
