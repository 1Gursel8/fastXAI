"""Adım 22 rapor görselleri — YALNIZCA kayıtlı veriden (results/step22_karsilastirmalar/*/data/), ölçüm yapmaz.

  .venv/bin/python -m benchmark.generate_reports step22
Veri: benchmark/ablation.py (bileşenler), ablation_extra.py (uzay, toplu, doygunluk, ε, doğrulama, tohum),
ideal_selection.py (ideal seçim), system_compare.py + system_summary.py (sistem). Her konu kendi alt klasöründe; verisi
olmayan konu atlanır.
"""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import (NEUTRAL, REPO_ROOT, SEQ_BLUE, SERIES, TEXT, TEXT_2, apply_style, finish, plt,
                                    step_dirs, table, tr, tr_axis, tr_int)

STEP22 = "step22_karsilastirmalar"
TREES = ("accept", "reject")
TREE_LABEL = {"accept": "Onay ağacı", "reject": "Red ağacı"}
TREE_COLOR = {"accept": SERIES[0], "reject": SERIES[1]}
GROUP_LABEL = {"temel": "Temel", "kural": "Kapı kuralı (güvenlik payı)", "d": "Boyut d", "oznitelik": "Öznitelik kolu",
               "olcek": "Kümeleme ölçeği", "havuz": "Havuz genişletme", "sinir": "Sınıra-yakınlık kapısı",
               "kombinasyon": "Birleşim (2. aşama)"}
GROUP_ORDER = list(GROUP_LABEL)
SYS_COLOR = {"S1": SERIES[1], "S1tek": "#f2a27f", "S2": NEUTRAL, "S3": SERIES[0], "S2api4": "#b8b7b2",
             "S3api4": "#6da7ec"}
SYS_LABEL = {"S1": "S1 senkron saf TreeSHAP (5 süreç)", "S1tek": "S1 tek süreç", "S2": "S2 asenkron önbelleksiz",
             "S3": "S3 Fast-XAI", "S2api4": "S2, API 4 süreç", "S3api4": "S3, API 4 süreç"}
MACHINE = "Apple M1, 8 GB"
DOCKER = "Docker Desktop (Linux arm64 VM, 8 CPU, 4 GB; Apple M1)"


def _src(d, files=""):
    try:
        rel = d["data"].resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        rel = d["data"].as_posix()
    return f"Kaynak: {rel}/{files}"


def P(v, digits=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"%{tr(100 * v, digits)}"


def F(v, digits=2):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else tr(v, digits)


def T4(v):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else tr(v, 4)


def _readme(d, title, intro, figs, tabs, data):
    lines = [f"# {title}", "", intro, "", "## Grafikler (`figures/`)", "", "| Dosya | Ne gösteriyor |", "|---|---|"]
    lines += [f"| `{a}` | {b} |" for a, b in figs]
    lines += ["", "## Tablolar (`tables/`, PNG + Markdown)", "", "| Dosya | İçerik |", "|---|---|"]
    lines += [f"| `{a}` | {b} |" for a, b in tabs]
    lines += ["", "## Veri (`data/`)", "", "| Dosya | İçerik |", "|---|---|"]
    lines += [f"| `{a}` | {b} |" for a, b in data]
    (d["base"] / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ======================================================================== 1. bileşen taramaları
def bilesenler() -> list:
    d = step_dirs(f"{STEP22}/bilesenler")
    f = d["data"] / "step22_arms.csv"
    if not f.exists():
        return []
    A = pd.read_csv(f)
    meta = json.loads((d["data"] / "step22_arms.json").read_text())
    tr_ = pd.read_csv(d["data"] / "step22_golden_trace.csv") if (d["data"] / "step22_golden_trace.csv").exists() else None
    O = A[A.subset == "overall"].copy()
    O["gorder"] = O["group"].map({g: i for i, g in enumerate(GROUP_ORDER)})
    O = O.sort_values(["gorder", "served_rate"], ascending=[True, False])
    base = O[O.arm == "base"].iloc[0]
    n_val = int(base["n"])
    cond = (f"val ({tr_int(n_val)} başvuru) · her kolda ağaç başına eşik: kaba ızgara (0,02) + golden-section (D1) · kapı: "
            f"kritik tutarsızlığın %95 Wilson üst sınırı ≤ %25 (K27) · motor cpp_custom · {MACHINE}")
    out = []

    # F1 — kollar: kapsam (bootstrap GA) + kritik tutarsızlık
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 0.42 * len(O) + 1.6), sharey=True,
                                  gridspec_kw={"width_ratios": [2.2, 1]})
    y = np.arange(len(O))[::-1]
    cols = [SERIES[0] if g not in ("kural",) else NEUTRAL for g in O.group]
    ax.barh(y, 100 * O.served_rate, color=cols, height=0.62)
    ax.errorbar(100 * O.served_rate, y, xerr=[100 * (O.served_rate - O.served_rate_ci_lo),
                                               100 * (O.served_rate_ci_hi - O.served_rate)],
                fmt="none", ecolor=TEXT, elinewidth=1, capsize=2.5)
    ax.axvline(100 * base.served_rate, color=TEXT, lw=1, ls="--")
    ax.axvspan(100 * base.served_rate_ci_lo, 100 * base.served_rate_ci_hi, color="#e3eefb", zorder=0)
    for yi, (_, r) in zip(y, O.iterrows()):
        ax.text(100 * r.served_rate_ci_hi + 0.6, yi, P(r.served_rate), va="center", fontsize=8, color=TEXT)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.label}" for _, r in O.iterrows()], fontsize=8.5)
    ax.set_xlabel("Sunulan oran (%; çizgi: %95 bootstrap GA; mavi bant: temel kolun GA'sı)")
    ax.set_xlim(0, 100 * O.served_rate_ci_hi.max() * 1.15)
    tr_axis(ax, "x")
    ax2.barh(y, 100 * O.critical_discrepancy, color=SERIES[1], height=0.62)
    ax2.axvline(25, color=TEXT, lw=1, ls="--")
    for yi, (_, r) in zip(y, O.iterrows()):
        ax2.text(100 * r.critical_discrepancy + 0.4, yi, P(r.critical_discrepancy), va="center", fontsize=8)
    ax2.set_xlabel("Kritik tutarsızlık, sunulanlarda (%)")
    ax2.set_xlim(0, 32)
    tr_axis(ax2, "x")
    p = d["figures"] / "F1_kollar_kapsam.png"
    finish(fig, p, "Her bileşen seçeneği: aynı doğruluk güvencesinde ne kadar kapsam?", cond, _src(d, "step22_arms.csv"))
    out.append(p)

    # F2 — ağaç başına kapsam ve Wilson üst sınırı
    fig, axes = plt.subplots(1, 2, figsize=(13, 0.42 * len(O) + 1.6), sharey=True)
    for ax, kind in zip(axes, TREES):
        K = A[A.subset == kind].set_index("arm").loc[O.arm]
        ax.barh(y, 100 * K.served_rate, color=TREE_COLOR[kind], height=0.62)
        for yi, (_, r) in zip(y, K.iterrows()):
            ax.text(100 * r.served_rate + 0.6, yi, f"{P(r.served_rate)} · tutarsızlık {P(r.critical_discrepancy)} "
                                                   f"(üst {P(r.critical_discrepancy_wilson_hi)})",
                    va="center", fontsize=7.2, color=TEXT_2)
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        ax.set_xlim(0, 135)
        ax.set_xlabel("Sunulan oran (%)")
        tr_axis(ax, "x")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(O.label, fontsize=8.5)
    p = d["figures"] / "F2_agac_basina.png"
    finish(fig, p, "Ağaç başına kapsam; kritik tutarsızlık ve Wilson %95 üst sınırı (≤ %25 güvencesi)", cond,
           _src(d, "step22_arms.csv"))
    out.append(p)

    # F3 — kapsam ↔ maliyet
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
    for ax, (col, lab, lim) in zip(axes, (("memory_mb", "İndeks belleği (MB)", 500),
                                          ("query_p99_us", "Tekil sorgu p99 (µs, iki ağaç)", 1000))):
        for g, sub in O.groupby("group"):
            ax.scatter(sub[col], 100 * sub.served_rate, s=34, label=GROUP_LABEL.get(g, g),
                       color=SERIES[GROUP_ORDER.index(g) % 3] if g != "kural" else NEUTRAL,
                       marker="osD^vP*"[GROUP_ORDER.index(g) % 7], edgecolor="white", lw=0.5)
        for _, r in O.iterrows():
            ax.annotate(r.arm, (r[col], 100 * r.served_rate), xytext=(3, 3), textcoords="offset points", fontsize=6.5,
                        color=TEXT_2)
        ax.set_xlabel(lab + f" — kısıt ≤ {tr_int(lim)}")
        tr_axis(ax, "x")
    axes[0].set_ylabel("Sunulan oran (%)")
    axes[0].legend(fontsize=7.5, loc="lower right")
    p = d["figures"] / "F3_kapsam_maliyet.png"
    finish(fig, p, "Kapsam ↔ maliyet: bellek ve sorgu gecikmesi kısıtın çok altında", cond, _src(d, "step22_arms.csv"))
    out.append(p)

    # F4 — d taraması (boyut, öznitelik kolları dahil)
    D = O[O.group.isin(["temel", "d"])].sort_values("d")
    if len(D) > 2:
        fig, axes = plt.subplots(1, 3, figsize=(13, 4.0))
        axes[0].errorbar(D.d, 100 * D.served_rate, yerr=[100 * (D.served_rate - D.served_rate_ci_lo),
                                                         100 * (D.served_rate_ci_hi - D.served_rate)],
                         color=SERIES[0], marker="o", capsize=3)
        axes[0].set_ylabel("Sunulan oran (%)")
        axes[1].plot(D.d, 100 * D.top1_served, color=SERIES[0], marker="o", label="top-1 (sunulanlarda)")
        axes[1].plot(D.d, 100 * D.top3_served, color=SERIES[2], marker="s", label="ilk-3 örtüşme")
        axes[1].set_ylabel("%")
        axes[1].legend(fontsize=8)
        axes[2].plot(D.d, D.n_centroids / 1000, color=SERIES[1], marker="o", label="centroid (bin)")
        axes[2].set_ylabel("Centroid sayısı (bin)")
        ticks = [3, 4, 5, 6, 7, 8, 10, 15, 20, 52]
        for ax in axes:
            ax.set_xscale("log")
            ax.set_xlabel("d (seçilen öznitelik sayısı; log)")
            ax.set_xticks([t for t in ticks if t in set(D.d)])
            ax.set_xticklabels([str(t) for t in ticks if t in set(D.d)])
            ax.minorticks_off()
            tr_axis(ax, "y")
        for _, r in D.iterrows():
            if r.d in (3, 6, 10, 20, 52):
                axes[2].annotate(f"p50 {tr(r.query_p50_us, 1)} µs", (r.d, r.n_centroids / 1000), xytext=(6, -12),
                                 textcoords="offset points", fontsize=7, color=TEXT_2, ha="left")
        axes[2].set_ylim(bottom=0)
        best = D.loc[D.served_rate.idxmax()]
        axes[0].annotate(f"d = {int(best.d)}: {P(best.served_rate)}", (best.d, 100 * best.served_rate), xytext=(12, 2),
                         textcoords="offset points", fontsize=8, bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
        p = d["figures"] / "F4_d_taramasi.png"
        finish(fig, p, "Boyut d: kapsam, doğruluk ve indeks büyüklüğü (her d kendi eşiği ve kapısıyla)", cond,
               _src(d, "step22_arms.csv"))
        out.append(p)

    # F5 — kümeleme ölçeği
    S = O[(O.group == "olcek") | (O.arm == "base")].sort_values("scale")
    if len(S) > 2:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.0))
        axes[0].errorbar(S.scale, 100 * S.served_rate, yerr=[100 * (S.served_rate - S.served_rate_ci_lo),
                                                             100 * (S.served_rate_ci_hi - S.served_rate)],
                         color=SERIES[0], marker="o", capsize=3)
        axes[0].set_ylabel("Sunulan oran (%)")
        axes[1].plot(S.scale, S.memory_mb, color=SERIES[1], marker="o", label="indeks belleği (MB)")
        axes[1].set_ylabel("İndeks belleği (MB)")
        for _, r in S.iterrows():
            ta = A[(A.arm == r.arm) & (A.subset == "accept")].iloc[0]
            tj = A[(A.arm == r.arm) & (A.subset == "reject")].iloc[0]
            axes[0].annotate(f"T {tr(ta.t_norm, 3)} / {tr(tj.t_norm, 3)}", (r.scale, 100 * r.served_rate),
                             xytext=(6, 6), textcoords="offset points", fontsize=7, color=TEXT_2,
                             bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
            axes[1].annotate(f"{tr_int(int(r.n_centroids))} centroid", (r.scale, r.memory_mb), xytext=(4, 4),
                             textcoords="offset points", fontsize=7, color=TEXT_2)
        for ax in axes:
            ax.set_xlabel("Kümeleme ölçeği (kümeleme eşiği = ölçek · T)")
            ax.set_xticks(S.scale)
            tr_axis(ax, "x")
            tr_axis(ax, "y")
        p = d["figures"] / "F5_kumeleme_olcegi.png"
        finish(fig, p, "Kümeleme ölçeği ile eşik birlikte: kapsam ve bellek (her ölçekte eşik yeniden aranır)", cond,
               _src(d, "step22_arms.csv"))
        out.append(p)

    # F6 — eşik arama izleri (temel + birkaç kol): kapsam(T) ızgarası ve seçilen nokta
    if tr_ is not None:
        ev = pd.read_csv(d["data"] / "step22_threshold_evals.csv.gz")
        show = [a for a in ["base", "d6", "d20", "scale1.0", "scale0.25", "combo_d6+pool_both+scale0.25"] if a in set(ev.arm)]
        fig, axes = plt.subplots(2, len(show), figsize=(max(11, 3.2 * len(show) + 1), 6.2), sharey="row", squeeze=False)
        for j, arm in enumerate(show):
            for i, kind in enumerate(TREES):
                ax = axes[i, j]
                e = ev[(ev.arm == arm) & (ev.tree == kind)].sort_values("t_norm")
                grid = e[np.isclose((e.t_norm / 0.02) - np.round(e.t_norm / 0.02), 0, atol=1e-6)]
                ax.plot(grid.t_norm, 100 * grid.served_rate, color=TREE_COLOR[kind], marker="o", ms=2.8, lw=1.2)
                rest = e[~e.index.isin(grid.index)]
                ax.scatter(rest.t_norm, 100 * rest.served_rate, s=12, facecolor="white", edgecolor=TEXT, lw=0.8, zorder=3)
                sel = A[(A.arm == arm) & (A.subset == kind)].iloc[0]
                ax.axvline(sel.t_norm, color=TEXT, ls="--", lw=0.9)
                ax.set_title(f"{'ideal (d6+havuz+0,25)' if arm.startswith('combo_d6+pool') else arm} · "
                             f"{TREE_LABEL[kind].split()[0]}", fontsize=8.5, loc="left")
                tr_axis(ax, "x")
                tr_axis(ax, "y")
                if i == 1:
                    ax.set_xlabel("T (t_norm)")
            axes[0, 0].set_ylabel("Sunulan oran (%)")
            axes[1, 0].set_ylabel("Sunulan oran (%)")
        p = d["figures"] / "F6_esik_arama_izleri.png"
        finish(fig, p, "Eşik araması: ızgara (çizgi), golden-section (daire), seçilen T (kesikli)",
               cond + " · eğri basamaklı ve tek tepeli değil (D1)", _src(d, "step22_threshold_evals.csv.gz"))
        out.append(p)

    # F7 — yalın golden-section ↔ ızgara + golden (D1) temel kolda
    gold = meta.get("base_golden_only")
    # F8 — kural karşılaştırması
    Rr = A[A.arm.isin(["base", "rule_point", "rule_fixed24"]) & A.subset.isin(TREES)]
    if Rr.arm.nunique() == 3:
        lab = {"rule_point": "Pay yok\n(nokta ≤ %25)", "rule_fixed24": "Sabit pay\n(nokta ≤ %24)",
               "base": "Wilson %95\nüst sınır ≤ %25"}
        order = ["rule_point", "rule_fixed24", "base"]
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        w = 0.36
        x = np.arange(3)
        for k, kind in enumerate(TREES):
            K = Rr[Rr.subset == kind].set_index("arm").loc[order]
            axes[0].bar(x + (k - 0.5) * w, 100 * K.served_rate, w, color=TREE_COLOR[kind], label=TREE_LABEL[kind])
            axes[1].bar(x + (k - 0.5) * w, 100 * K.critical_discrepancy, w, color=TREE_COLOR[kind], label=TREE_LABEL[kind])
            axes[1].errorbar(x + (k - 0.5) * w, 100 * K.critical_discrepancy,
                             yerr=[100 * (K.critical_discrepancy - K.critical_discrepancy_wilson_lo),
                                   100 * (K.critical_discrepancy_wilson_hi - K.critical_discrepancy)],
                             fmt="none", ecolor=TEXT, capsize=3, lw=1)
            for xi, v in zip(x, K.served_rate):
                axes[0].text(xi + (k - 0.5) * w, 100 * v + 0.8, P(v), ha="center", fontsize=7.5)
        axes[1].axhline(25, color=TEXT, ls="--", lw=1)
        for ax, yl in zip(axes, ("Sunulan oran (%)", "Kritik tutarsızlık (%; Wilson %95 GA)")):
            ax.set_xticks(x)
            ax.set_xticklabels([lab[o] for o in order], fontsize=8.5)
            ax.set_ylabel(yl)
            tr_axis(ax, "y")
        axes[0].set_ylim(0, 92)
        axes[0].legend(fontsize=8, ncol=2, loc="upper center")
        axes[1].set_ylim(15, 30)
        p = d["figures"] / "F7_guvenlik_payi.png"
        finish(fig, p, "Güvenlik payının bedeli: kapsam ne kadar düşüyor, güvence ne kadar artıyor?", cond,
               _src(d, "step22_arms.csv"))
        out.append(p)

    # F9 — sabit eşik (adım 20) ↔ kol başına aranan eşik
    if "fixed_t20_served_rate" in O:
        Fx = O.dropna(subset=["fixed_t20_served_rate"])
        fig, ax = plt.subplots(figsize=(11, 0.36 * len(Fx) + 1.5))
        yy = np.arange(len(Fx))[::-1]
        ax.barh(yy + 0.18, 100 * Fx.served_rate, 0.36, color=SERIES[0], label="eşik bu kolda aranmış (K27 #3)")
        ax.barh(yy - 0.18, 100 * Fx.fixed_t20_served_rate, 0.36, color=NEUTRAL, label="adım 20 eşikleri sabit, kapı yeniden")
        ax.set_yticks(yy)
        ax.set_yticklabels(Fx.label, fontsize=8)
        ax.set_xlabel("Sunulan oran (%)")
        ax.legend(fontsize=8, loc="lower right")
        tr_axis(ax, "x")
        p = d["figures"] / "F8_sabit_esik_karsilastirma.png"
        finish(fig, p, "Her kolda eşiği yeniden aramak ne kazandırıyor?", cond, _src(d, "step22_arms.csv"))
        out.append(p)

    # F10 — sınır bandı kırılımı
    pairs = [("base", "boundary", "temel (d 10)"), ("combo_d6+pool_both+scale0.25", "ideal_boundary", "ideal")]
    pairs = [pr for pr in pairs if {pr[0], pr[1]} <= set(A.arm)]
    if pairs:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        xl, k = [], 0
        for off, (a0, a1, lab) in enumerate(pairs):
            for j, (arm, kap) in enumerate(((a0, "kapalı"), (a1, "açık"))):
                K = A[(A.arm == arm)].set_index("subset")
                for gi, g in enumerate(("near", "far")):
                    x = off * 2.6 + gi
                    axes[0].bar(x + (j - 0.5) * 0.4, 100 * K.loc[g, "served_rate"], 0.4, color=SERIES[j],
                                label=f"sınır kapısı {kap}" if (off == 0 and gi == 0) else None)
                    cd = K.loc[g, "critical_discrepancy"]
                    axes[1].bar(x + (j - 0.5) * 0.4, 100 * (0 if cd != cd else cd), 0.4, color=SERIES[j])
                    axes[0].text(x + (j - 0.5) * 0.4, 100 * K.loc[g, "served_rate"] + 1, P(K.loc[g, "served_rate"]),
                                 ha="center", fontsize=7)
            xl += [(off * 2.6, f"{lab}\nsınıra yakın"), (off * 2.6 + 1, f"{lab}\nuzak")]
        for ax, yl in zip(axes, ("Sunulan oran (%)", "Kritik tutarsızlık (%)")):
            ax.set_xticks([x for x, _ in xl])
            ax.set_xticklabels([t for _, t in xl], fontsize=8)
            ax.set_ylabel(yl)
            tr_axis(ax, "y")
        axes[1].axhline(25, color=TEXT, ls="--", lw=1)
        axes[0].legend(fontsize=8)
        p = d["figures"] / "F9_sinir_bandi.png"
        finish(fig, p, "Sınıra-yakınlık kapısı: yakın grupta sunum kalkıyor, uzak grupta kapı gevşiyor (temel ve ideal)", cond,
               _src(d, "step22_arms.csv"))
        out.append(p)

    # F11 — birleşimler: etkileşim (toplanabilirlik)
    Cb = O[(O.group == "kombinasyon") & O.arm.str.startswith("combo_")]
    if len(Cb):
        fig, ax = plt.subplots(figsize=(11, 0.5 * len(Cb) + 1.8))
        yy = np.arange(len(Cb))[::-1]
        b0 = base.served_rate
        add = []
        for _, r in Cb.iterrows():
            parts = r.arm.replace("combo_", "").split("+")
            add.append(sum(O[O.arm == p_].served_rate.iloc[0] - b0 for p_ in parts if (O.arm == p_).any()))
        ax.barh(yy + 0.18, 100 * (Cb.served_rate - b0), 0.36, color=SERIES[0], label="ölçülen artış (birleşim)")
        ax.barh(yy - 0.18, 100 * np.array(add), 0.36, color=NEUTRAL, label="tek tek artışların toplamı")
        ax.set_yticks(yy)
        ax.set_yticklabels(Cb.label, fontsize=8)
        ax.axvline(0, color=TEXT, lw=0.8)
        ax.set_xlabel("Temel kola göre kapsam artışı (puan)")
        ax.legend(fontsize=8)
        tr_axis(ax, "x")
        p = d["figures"] / "F10_birlesimler.png"
        finish(fig, p, "İkinci aşama: etkili etkenler birlikte ne veriyor? (etkileşim)", cond, _src(d, "step22_arms.csv"))
        out.append(p)

    # ---------------------------------------------------------------- tablolar
    rows = [[r.label, P(r.served_rate), f"{P(r.served_rate_ci_lo)}–{P(r.served_rate_ci_hi)}", P(r.critical_discrepancy),
             P(r.top1_served), P(r.top3_served), F(r.cosine_served, 3), F(r.kendall_served, 3),
             tr_int(int(r.n_centroids)), tr(r.memory_mb, 1), tr(r.query_p50_us, 1), tr(r.query_p99_us, 1)]
            for _, r in O.iterrows()]
    out += table(rows, ["Kol", "Kapsam", "%95 GA", "Kritik\ntutarsızlık", "Top-1", "İlk-3", "Kosinüs", "Kendall τ",
                        "Centroid", "Bellek\n(MB)", "Sorgu\np50 µs", "Sorgu\np99 µs"], d, "T1_kollar_ozet",
                 "Adım 22 bileşen kolları (val): kapsam, doğruluk ve maliyet", cond,
                 col_widths=[3.6, 1.0, 1.6, 1.1, 0.9, 0.9, 0.9, 0.9, 1.1, 0.9, 0.9, 0.9],
                 highlight_rows=[i for i, (_, r) in enumerate(O.iterrows()) if r.arm == "base"])
    rows = []
    for _, r in O.iterrows():
        a = A[(A.arm == r.arm) & (A.subset == "accept")].iloc[0]
        j = A[(A.arm == r.arm) & (A.subset == "reject")].iloc[0]
        rows.append([r.label, int(r.d), T4(a.t_norm), F(a.gate), P(a.served_rate), P(a.critical_discrepancy),
                     P(a.critical_discrepancy_wilson_hi), T4(j.t_norm), F(j.gate), P(j.served_rate),
                     P(j.critical_discrepancy), P(j.critical_discrepancy_wilson_hi)])
    out += table(rows, ["Kol", "d", "Onay T", "Onay g", "Onay\nkapsam", "Onay\ntutars.", "Onay\nWilson üst", "Red T",
                        "Red g", "Red\nkapsam", "Red\ntutars.", "Red\nWilson üst"], d, "T2_agac_basina",
                 "Ağaç başına seçilen eşik, kapı, kapsam ve tutarsızlık (val)", cond,
                 col_widths=[3.6, 0.5, 0.9, 0.7, 0.9, 0.9, 0.9, 0.9, 0.7, 0.9, 0.9, 0.9])
    rows = []
    for _, r in O.iterrows():
        a = A[(A.arm == r.arm) & (A.subset == "accept")].iloc[0]
        j = A[(A.arm == r.arm) & (A.subset == "reject")].iloc[0]
        rows.append([r.label, tr_int(int(a.n_points)), tr_int(int(j.n_points)), tr(a.compression_ratio, 2),
                     tr(j.compression_ratio, 2), P(a.singleton_share), P(j.singleton_share),
                     tr(a.clustering_s + j.clustering_s, 1), tr(a.centroid_shap_s + j.centroid_shap_s, 1),
                     P(a.decision_consistent_share), P(j.decision_consistent_share), tr(r.seconds_total / 60, 1)])
    out += table(rows, ["Kol", "Onay\nnokta", "Red\nnokta", "Onay\nsıkıştırma", "Red\nsıkıştırma", "Onay tekil\ncentroid",
                        "Red tekil\ncentroid", "Kümeleme\nsn", "Centroid\nSHAP sn", "Onay karar\ntutarlı", "Red karar\ntutarlı",
                        "Kol süresi\ndk"], d, "T3_kurulum",
                 "İndeks kurulumu: nokta, sıkıştırma, süre ve centroid–karar tutarlılığı (seçilen eşikte)", cond,
                 col_widths=[3.6, 1, 1, 1, 1, 1, 1, 0.9, 0.9, 1, 1, 0.9])
    gold = meta.get("arms", {}).get("base", {})
    _readme(d, "Adım 22 — Bileşen taramaları (çevrimdışı, val)",
            "Her bileşen seçeneği temel yapılandırmadan (d 10, ölçek 0,5, havuz yok, sınır kapısı kapalı) yalnızca bir "
            "etkende ayrılır; her kolda eşik ağaç başına aranır (kaba ızgara + golden-section, D1), kapı Wilson kuralıyla "
            "(K27 #2) seçilir. Seçim val'de; test kullanılmaz. Üretim: `benchmark.ablation phase1`, "
            "`benchmark.ideal_selection phase2`, görseller `benchmark.generate_reports step22`.",
            [("F1_kollar_kapsam.png", "Her kolun kapsamı (bootstrap %95 GA) ve kritik tutarsızlığı"),
             ("F2_agac_basina.png", "Ağaç başına kapsam, tutarsızlık ve Wilson üst sınırı"),
             ("F3_kapsam_maliyet.png", "Kapsam ↔ indeks belleği ve tekil sorgu p99"),
             ("F4_d_taramasi.png", "Boyut d: kapsam, top-1 / ilk-3, centroid sayısı"),
             ("F5_kumeleme_olcegi.png", "Kümeleme ölçeği: kapsam ve bellek (eşikle birlikte)"),
             ("F6_esik_arama_izleri.png", "Eşik arama izleri (ızgara + golden-section)"),
             ("F7_guvenlik_payi.png", "Kapı kuralları: pay yok / sabit pay / Wilson"),
             ("F8_sabit_esik_karsilastirma.png", "Kol başına eşik araması ↔ adım 20 eşikleri sabit"),
             ("F9_sinir_bandi.png", "Sınıra-yakınlık kapısı: yakın / uzak grupta kapsam ve tutarsızlık"),
             ("F10_birlesimler.png", "İkinci aşama birleşimleri: ölçülen ↔ toplanır artış")],
            [("T1_kollar_ozet", "Bütün kollar: kapsam, GA, doğruluk metrikleri, maliyet"),
             ("T2_agac_basina", "Ağaç başına eşik, kapı, kapsam, tutarsızlık, Wilson üst sınırı"),
             ("T3_kurulum", "Kurulum: nokta, sıkıştırma, süreler, centroid–karar tutarlılığı")],
            [("step22_arms.csv", "Kol × alt küme (toplam, onay, red, sınıra yakın, uzak) özet satırları"),
             ("step22_arms.json", "Koşullar + her kolun tam sonucu (arama özetleri dahil)"),
             ("step22_golden_trace.csv", "Golden-section değerlendirmeleri (x, kayıp, aralık)"),
             ("step22_threshold_evals.csv.gz", "Her denenen eşikte ağaç: centroid, hit, kapı, kapsam, süre"),
             ("step22_queries_val.csv.gz", "Kol × val sorgusu: hit, sunuldu, top-1, uzaklık, marj, ilk-3, kosinüs")])
    return out


# ======================================================================== 2. ideal seçim
def ideal_secim() -> list:
    d = step_dirs(f"{STEP22}/ideal_secim")
    f = d["data"] / "step22_ideal_candidates.csv"
    if not f.exists():
        return []
    C = pd.read_csv(f)
    J = json.loads((d["data"] / "step22_ideal_selection.json").read_text())
    ideal = J["ideal"]
    cond = ("val · kısıt: her ağaçta kritik tutarsızlığın Wilson %95 üst sınırı ≤ %25, tekil sorgu p99 ≤ 1 ms, bellek ≤ "
            "500 MB · ölçüt: en çok kapsam; bootstrap GA içinde eşitlikte en az bellek, sonra en düşük p50 (K27 #1)")
    out = []
    fig, ax = plt.subplots(figsize=(11, 5.2))
    for _, r in C.iterrows():
        col = SERIES[0] if r.eligible else NEUTRAL
        mk = "*" if r.selected else ("D" if r.statistically_equal else "o")
        ax.errorbar(r.memory_mb, 100 * r.served_rate, yerr=[[100 * (r.served_rate - r.served_lo)],
                                                            [100 * (r.served_hi - r.served_rate)]],
                    fmt=mk, color=SERIES[1] if r.selected else col, ms=14 if r.selected else 6, capsize=2, lw=0.8)
        if r.served_rate > 0.6 or r.served_rate < 0.47 or r.selected:      # kalabalık orta bölge etiketsiz (T1'de hepsi)
            ax.annotate(r.arm.replace("combo_", ""), (r.memory_mb, 100 * r.served_rate), xytext=(5, 3),
                        textcoords="offset points", fontsize=7, color=TEXT_2)
    best = C[C.best_coverage].iloc[0]
    ax.axhspan(100 * best.served_lo, 100 * best.served_hi, color="#e3eefb", zorder=0)
    ax.set_xlabel("İndeks belleği (MB)")
    ax.set_ylabel("Sunulan oran (%; %95 bootstrap GA)")
    tr_axis(ax, "x")
    tr_axis(ax, "y")
    ax.text(0.01, 0.02, "★ seçilen · ◆ en iyiyle istatistiksel olarak eşit · mavi: aday (kısıtları sağlıyor) · gri: aday değil "
                        "(kural kolu ya da kısıt dışı) · bant: en iyi adayın GA'sı", transform=ax.transAxes, fontsize=7.5,
            color=TEXT_2)
    p = d["figures"] / "F1_aday_secimi.png"
    finish(fig, p, f"İdeal Fast-XAI: {ideal['spec']['label']}", cond, _src(d, "step22_ideal_candidates.csv"))
    out.append(p)
    C2 = C.sort_values("served_rate", ascending=False)
    rows = [[r.arm, "evet" if r.eligible else "hayır", P(r.served_rate), f"{P(r.served_lo)}–{P(r.served_hi)}",
             P(r.wilson_hi_accept), P(r.wilson_hi_reject), tr(r.memory_mb, 1), tr(r.p50_us, 1), tr(r.p99_us, 1),
             "★" if r.selected else ("=" if r.statistically_equal else "")] for _, r in C2.iterrows()]
    out += table(rows, ["Kol", "Aday", "Kapsam", "%95 GA", "Onay\nWilson üst", "Red\nWilson üst", "Bellek\nMB",
                        "p50 µs", "p99 µs", "Seçim"], d, "T1_adaylar", "İdeal seçim: adaylar ve ölçüt", cond,
                 col_widths=[3.0, 0.7, 1, 1.6, 1, 1, 0.9, 0.8, 0.8, 0.6],
                 highlight_rows=[i for i, (_, r) in enumerate(C2.iterrows()) if r.selected])
    s = ideal["spec"]
    rows = [["Kol", s["name"] + " — " + s["label"]], ["d / öznitelikler", f"{ideal['d']}: " + ", ".join(ideal["features"])],
            ["Kümeleme ölçeği", tr(s["scale"], 2)], ["Havuz", s["pool"]], ["Sınıra-yakınlık kapısı", "açık" if s["boundary"] else "kapalı"],
            ["Eşik T (onay / red)", f"{T4(ideal['t_norm']['accept'])} / {T4(ideal['t_norm']['reject'])}"],
            ["Kapı g (onay / red)", f"{F(ideal['gates']['accept'])} / {F(ideal['gates']['reject'])}"],
            ["Kapı kuralı", "Wilson %95 üst sınır ≤ %25"], ["Motor / ε / leaf_size", "cpp_custom / 0 / config"],
            ["Doğrulama oranı", "1,0 (K27 #4)"],
            ["val kapsam / tutarsızlık", f"{P(ideal['val']['overall']['served_rate'])} / {P(ideal['val']['overall']['critical_discrepancy'])}"],
            ["İndeks belleği", f"{tr(ideal['index_memory_mb'], 1)} MB"]]
    out += table(rows, ["Ayar", "Değer"], d, "T2_ideal_yapilandirma", "Seçilen ideal Fast-XAI yapılandırması", cond,
                 col_widths=[2.4, 9], align=["left", "left"])
    BA = d["data"] / "step22_before_after.csv"
    figs = [("F1_aday_secimi.png", "Adaylar: kapsam ↔ bellek, eşitlik bandı ve seçilen")]
    tabs = [("T1_adaylar", "Bütün kollar: aday mı, kapsam, Wilson üst sınırları, maliyet, seçim"),
            ("T2_ideal_yapilandirma", "Seçilen yapılandırmanın ayarları")]
    if BA.exists():
        B = pd.read_csv(BA)
        rows = [[r.config, r.split, P(r.served_rate), P(r.critical_discrepancy), P(r.critical_accept),
                 P(r.critical_reject), P(r.served_accept), P(r.served_reject), P(r.top1_served)] for _, r in B.iterrows()]
        out += table(rows, ["Yapılandırma", "Küme", "Kapsam", "Kritik\ntutarsızlık", "Onay\ntutars.", "Red\ntutars.",
                            "Onay\nkapsam", "Red\nkapsam", "Top-1"], d, "T3_once_sonra",
                     "Adım 20 sistemi ↔ ideal sistem: val (seçim) ve test (yalnızca nihai rapor)", cond,
                     col_widths=[3.4, 0.8, 1, 1.1, 1, 1, 1, 1, 0.9])
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
        for k, split in enumerate(("val", "test")):
            Bs = B[B.split == split]
            x = np.arange(len(Bs))
            axes[0].bar(x + (k - 0.5) * 0.36, 100 * Bs.served_rate, 0.36, color=SERIES[k], label=split)
            axes[1].bar(x + (k - 0.5) * 0.36, 100 * Bs.critical_discrepancy, 0.36, color=SERIES[k], label=split)
            for xi, v in zip(x, Bs.served_rate):
                axes[0].text(xi + (k - 0.5) * 0.36, 100 * v + 0.8, P(v), ha="center", fontsize=7.5)
            for xi, v in zip(x, Bs.critical_discrepancy):
                axes[1].text(xi + (k - 0.5) * 0.36, 100 * v + 0.3, P(v), ha="center", fontsize=7.5)
        for ax, yl in zip(axes, ("Sunulan oran (%)", "Kritik tutarsızlık (%)")):
            ax.set_xticks(np.arange(len(B.config.unique())))
            ax.set_xticklabels(B.config.unique(), fontsize=8.5)
            ax.set_ylabel(yl)
            tr_axis(ax, "y")
        axes[1].axhline(25, color=TEXT, ls="--", lw=1)
        axes[1].set_ylim(20, 27.5)
        axes[0].legend(fontsize=8)
        p = d["figures"] / "F2_once_sonra.png"
        finish(fig, p, "Adım 20 sistemi ↔ ideal sistem: val ve test (test seçimde kullanılmadı)", cond,
               _src(d, "step22_before_after.csv"))
        out.append(p)
        figs.append(("F2_once_sonra.png", "Adım 20 sistemi ↔ ideal: val ve test kapsam / tutarsızlık"))
        tabs.append(("T3_once_sonra", "Adım 20 ↔ ideal, val ve test, ağaç başına"))
    _readme(d, "Adım 22 — İdeal Fast-XAI yapılandırmasının seçimi",
            "Seçim ölçütü adımın başında kullanıcıyla tanımlandı (K27 #1). Seçim val'de; test yalnızca seçilen sistemin "
            "nihai raporu için. Üretim: `benchmark.ideal_selection select`.", figs, tabs,
            [("step22_ideal_candidates.csv", "Her kol: aday mı, kısıtlar, kapsam GA, maliyet, seçim işaretleri"),
             ("step22_ideal_selection.json", "Seçilen yapılandırma, ölçüt, kısıtlar, birleşim kolları"),
             ("step22_before_after.csv", "Adım 20 sistemi ↔ ideal sistem (val, test)"),
             ("step22_offline_test_ideal.json", "İdeal sistemin test kümesindeki çevrimdışı raporu (benchmark.offline_eval; "
                                                "ağaç ve sınır bandı kırılımları)")])
    return out


# ======================================================================== 3. uzay yöntemleri
def uzay() -> list:
    d = step_dirs(f"{STEP22}/uzay_yontemleri")
    f = d["data"] / "step22_space_methods.csv"
    if not f.exists():
        return []
    M = pd.read_csv(f)
    Bn = pd.read_csv(d["data"] / "step22_space_bins.csv")
    cond = ("val · mesafe birimi u = 0,15·√d (her uzayda spec §2.1'in boyuttan bağımsız birimi) · A: 5.000 rastgele çift / "
            "grup · B: 5.000 sorgu, kendi karar ağacındaki en yakın X_fit kaydı · D: bin başına 1.000 çift · " + MACHINE)
    out = []
    short = {"base": "d 10 (temel)", "dratio": "d 52 (oran)", "feat_amt_credit": "AMT_CREDIT\n(d 11)",
             "feat_credit_goods": "kredi/mal\n(d 11)"}
    names = [short.get(sp, f"d {dd}") for sp, dd in zip(M.space, M.d)]
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.0))
    x = np.arange(len(M))
    axes[0].bar(x - 0.27, -M.A_all_rho_cos, 0.27, color=SERIES[0], label="A rastgele çift (hepsi)")
    axes[0].bar(x, -M.B_rho_dist_cos, 0.27, color=SERIES[1], label="B en yakın komşu")
    axes[0].bar(x + 0.27, -M.D_rho_dist_cos, 0.27, color=SERIES[2], label="D katmanlı çift")
    axes[0].set_ylabel("−ρ (mesafe ↔ SHAP kosinüsü)\nbüyük = daha iyi")
    axes[0].legend(fontsize=7.5)
    axes[1].bar(x, 100 * M.B_share_within_unit, color=SERIES[0])
    axes[1].set_ylabel("B: en yakın komşusu\nu içinde olan sorgu (%)")
    axes[2].bar(x - 0.2, 100 * M.B_top1_within_unit, 0.4, color=SERIES[0], label="B: u içinde top-1")
    axes[2].bar(x + 0.2, 100 * M.D_top1_within_unit, 0.4, color=SERIES[2], label="D: u içinde top-1")
    axes[2].set_ylabel("Top-1 eşleşme (%)")
    axes[2].legend(fontsize=7.5)
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=7.5, rotation=60, ha="right")
        tr_axis(ax, "y")
    p = d["figures"] / "F1_uzay_yontemleri.png"
    finish(fig, p, "Öznitelik uzaylarının karşılaştırması: üç yöntem (A, B, D) aynı sonucu mu söylüyor?", cond,
           _src(d, "step22_space_methods.csv"))
    out.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3), sharey=True)
    for ax, meth in zip(axes, ("B", "D")):
        for i, (sp, g) in enumerate(Bn[(Bn.method == meth) & (Bn.n > 0)].groupby("space", sort=False)):
            mid = np.where(np.isinf(g.hi), g.lo * 1.5, (g.lo + g.hi) / 2)
            ax.plot(mid, 100 * g.top1, marker="o", ms=3, lw=1.3, label=sp, color=SEQ_BLUE[min(6, i)] if i < 7 else NEUTRAL)
        ax.axvline(1.0, color=TEXT, ls="--", lw=0.8)
        ax.set_xlabel("Mesafe / u")
        ax.set_title({"B": "B — en yakın komşu (seçim yanlılığı var)", "D": "D — katmanlı rastgele çiftler"}[meth],
                     loc="left", fontsize=9.5)
        tr_axis(ax, "x")
        tr_axis(ax, "y")
    axes[0].set_ylabel("Top-1 eşleşme (%)")
    axes[1].legend(fontsize=7, ncol=2)
    p = d["figures"] / "F2_mesafe_top1.png"
    finish(fig, p, "Mesafe arttıkça açıklama benzerliği nasıl düşüyor? (uzay başına)", cond,
           _src(d, "step22_space_bins.csv"))
    out.append(p)
    rows = [[r.space, int(r.d), F(r.A_all_rho_cos, 3), F(r.A_near_rho_cos, 3), F(r.A_far_rho_cos, 3), F(r.B_rho_dist_cos, 3),
             P(r.B_share_within_unit), P(r.B_top1_within_unit), F(r.D_rho_dist_cos, 3), F(r.D_rho_dist_top1, 3),
             P(r.D_top1_within_unit)] for _, r in M.iterrows()]
    out += table(rows, ["Uzay", "d", "A ρ\nhepsi", "A ρ\nyakın", "A ρ\nuzak", "B ρ", "B u içinde", "B top-1\n(u içi)",
                        "D ρ\nkosinüs", "D ρ\ntop-1", "D top-1\n(u içi)"], d, "T1_uzay_yontemleri",
                 "Uzay karşılaştırma yöntemleri A, B, D (val)", cond,
                 col_widths=[2.2, 0.5, 0.8, 0.8, 0.8, 0.8, 1, 1, 0.9, 0.9, 1])
    _readme(d, "Adım 22 — Öznitelik uzaylarının karşılaştırması: A, B, D yöntemleri",
            "Her öznitelik uzayı (d kolları ve öznitelik kolları) üç yöntemle değerlendirildi (K12): A rastgele çiftler "
            "(spec §7.2), B yerel en yakın komşu, D mesafeye göre katmanlı çiftler (adil karşılaştırma için birincil). "
            "Üretim: `benchmark.ablation_extra spaces`.",
            [("F1_uzay_yontemleri.png", "Uzay başına ρ (A, B, D), B'de eşik içi pay ve top-1"),
             ("F2_mesafe_top1.png", "Mesafe bin'i ↔ top-1 (B ve D), uzay başına")],
            [("T1_uzay_yontemleri", "Bütün ölçüler")],
            [("step22_space_methods.csv", "Uzay başına özet"), ("step22_space_bins.csv", "B ve D mesafe bin'leri"),
             ("step22_space_methods.json", "Koşullar")])
    return out


# ======================================================================== 4. doygunluk, ε, toplu, doğrulama, tohum
def doygunluk() -> list:
    d = step_dirs(f"{STEP22}/doygunluk")
    f = d["data"] / "step22_saturation.csv"
    if not f.exists():
        return []
    S = pd.read_csv(f)
    J = json.loads((d["data"] / "step22_saturation.json").read_text())["conditions"]
    cond = (f"val · ideal yapılandırma ({J['ideal']}) · eşik sabit; kapı sabit ve her boyutta yeniden (Wilson) · alt "
            f"örnekler 3 tohum · " + MACHINE)
    g = S.groupby("n_points").agg(["mean", "min", "max"]).reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    xs = g["n_points"]
    for col, lab, c in (("hit_rate", "hit (eşik içinde centroid)", SERIES[2]),
                        ("served_rate_reselected", "kapsam (kapı yeniden)", SERIES[0]),
                        ("served_rate_fixed_gate", "kapsam (ideal kapı sabit)", NEUTRAL)):
        axes[0].plot(xs, 100 * g[(col, "mean")], marker="o", color=c, label=lab)
        axes[0].fill_between(xs, 100 * g[(col, "min")], 100 * g[(col, "max")], color=c, alpha=0.15)
    axes[0].set_xscale("log")
    axes[0].set_xlabel("İndekse giren kayıt sayısı (log)")
    axes[0].set_ylabel("%")
    axes[0].legend(fontsize=8)
    axes[1].plot(xs, g[("n_centroids", "mean")] / 1000, marker="o", color=SERIES[1])
    axes[1].set_xscale("log")
    axes[1].set_xlabel("İndekse giren kayıt sayısı (log)")
    axes[1].set_ylabel("Centroid (bin)")
    for ax in axes:
        tr_axis(ax, "y")
    p = d["figures"] / "F1_doygunluk.png"
    finish(fig, p, "İndeks büyüdükçe isabet ve kapsam doyuyor mu? (spec §7.1, statik indeks gerekçesi)", cond,
           _src(d, "step22_saturation.csv"))
    rows = [[tr_int(int(r.n_points)), int(r.seed), "evet" if r.pool_expanded else "", tr_int(int(r.n_centroids)),
             P(r.hit_rate), P(r.served_rate_fixed_gate), P(r.served_rate_reselected), F(r.gate_accept), F(r.gate_reject)]
            for _, r in S.iterrows()]
    out = [p] + table(rows, ["Kayıt", "Tohum", "Havuz\nek", "Centroid", "Hit", "Kapsam\n(kapı sabit)", "Kapsam\n(kapı yeniden)",
                             "Onay g", "Red g"], d, "T1_doygunluk", "Doygunluk eğrisi (val)", cond,
                      col_widths=[1.1, 0.6, 0.6, 1, 0.9, 1.1, 1.1, 0.8, 0.8])
    _readme(d, "Adım 22 — Doygunluk eğrisi (indeks büyüklüğü ↔ isabet)", "Spec §7.1. Üretim: `benchmark.ablation_extra saturation`.",
            [("F1_doygunluk.png", "Kayıt sayısı ↔ hit / kapsam / centroid")], [("T1_doygunluk", "Her boyut ve tohum")],
            [("step22_saturation.csv", "Boyut × tohum"), ("step22_saturation.json", "Koşullar")])
    return out


def epsilon() -> list:
    d = step_dirs(f"{STEP22}/epsilon")
    f = d["data"] / "step22_epsilon.csv"
    if not f.exists():
        return []
    E = pd.read_csv(f)
    J = json.loads((d["data"] / "step22_epsilon.json").read_text())["conditions"]
    cond = f"val · ideal yapılandırma ({J['ideal']}) · motor cpp_custom · sistem ε = 0 kalır (K24) · " + MACHINE
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].plot(E.epsilon, E.single_p50_us, marker="o", color=SERIES[0], label="tekil p50")
    axes[0].plot(E.epsilon, (E.batch_us_accept + E.batch_us_reject) / 2, marker="s", color=SERIES[2],
                 label="toplu (sorgu başına, iki ağaç ort.)")
    axes[0].set_ylabel("µs")
    axes[0].legend(fontsize=8)
    for col, lab, c in (("centroid_changed", "centroid değişti", SERIES[1]), ("served_changed", "sunulma değişti", SERIES[0]),
                        ("hit_changed", "hit değişti", NEUTRAL)):
        axes[1].plot(E.epsilon, 100 * E[col], marker="o", color=c, label=lab)
    axes[1].set_ylabel("ε = 0'a göre sorguların %'si")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.set_xlabel("ε")
        tr_axis(ax, "x")
        tr_axis(ax, "y")
    p = d["figures"] / "F1_epsilon.png"
    finish(fig, p, "ε-yaklaşık arama: hız kazancı ↔ sonuç sapması (ideal indeks)", cond, _src(d, "step22_epsilon.csv"))
    rows = [[tr(r.epsilon, 2), tr(r.single_p50_us, 2), tr(r.single_p99_us, 1), tr(r.batch_us_accept, 2),
             tr(r.batch_us_reject, 2), P(r.centroid_changed, 2), P(r.hit_changed, 2), P(r.served_changed, 2),
             P(r.served_rate), P(r.critical_discrepancy)] for _, r in E.iterrows()]
    out = [p] + table(rows, ["ε", "Tekil\np50 µs", "Tekil\np99 µs", "Toplu onay\nµs/sorgu", "Toplu red\nµs/sorgu",
                             "Centroid\ndeğişti", "Hit\ndeğişti", "Sunulma\ndeğişti", "Kapsam", "Kritik\ntutarsızlık"],
                      d, "T1_epsilon", "ε-yaklaşık arama (val, ideal indeks)", cond)
    _readme(d, "Adım 22 — ε-yaklaşık arama (ideal indeks)", "Üretim: `benchmark.ablation_extra epsilon`. Bulgu; sistem ε = 0.",
            [("F1_epsilon.png", "ε ↔ süre ve sapma")], [("T1_epsilon", "ε başına")],
            [("step22_epsilon.csv", "ε başına ölçüler"), ("step22_epsilon.json", "Koşullar")])
    return out


def toplu() -> list:
    d = step_dirs(f"{STEP22}/toplu_islem")
    f = d["data"] / "step22_batch.csv"
    if not f.exists():
        return []
    B = pd.read_csv(f)
    g = B.groupby("batch_size")["us_per_sample"].agg(["median", "min", "max"]).reset_index()
    base = float(g[g.batch_size == 1]["median"].iloc[0])
    cond = "TreeSHAP (xgboost pred_contribs), nthread = 1 (worker düzeni), test başvuruları, 5 tekrar · " + MACHINE
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(g.batch_size, g["median"], marker="o", color=SERIES[0])
    ax.fill_between(g.batch_size, g["min"], g["max"], color=SERIES[0], alpha=0.15)
    for _, r in g.iterrows():
        ax.annotate(f"{tr(base / r['median'], 2)}×", (r.batch_size, r["median"]), xytext=(3, 5), textcoords="offset points",
                    fontsize=7.5, color=TEXT_2)
    ax.set_xscale("log")
    ax.set_xlabel("Toplu boyut (log)")
    ax.set_ylabel("Örnek başına süre (µs)")
    tr_axis(ax, "y")
    p = d["figures"] / "F1_toplu_kazanc.png"
    finish(fig, p, "Toplu TreeSHAP kazancı (batch_speedup): doğrulama worker'ının toplu işlemesi ne kazandırıyor?", cond,
           _src(d, "step22_batch.csv"))
    rows = [[tr_int(int(r.batch_size)), tr(r["median"], 1), tr(r["min"], 1), tr(r["max"], 1), tr(base / r["median"], 2) + "×"]
            for _, r in g.iterrows()]
    out = [p] + table(rows, ["Toplu boyut", "µs/örnek (medyan)", "en az", "en çok", "Tekile göre hız"], d, "T1_toplu",
                      "Toplu TreeSHAP: örnek başına süre", cond)
    _readme(d, "Adım 22 — Toplu TreeSHAP kazancı", "Spec §4.1 batch_speedup. Üretim: `benchmark.ablation_extra batch`.",
            [("F1_toplu_kazanc.png", "Toplu boyut ↔ örnek başına süre")], [("T1_toplu", "Boyut başına")],
            [("step22_batch.csv", "Her tekrar × boyut"), ("step22_batch.json", "Koşullar")])
    return out


def dogrulama() -> list:
    d = step_dirs(f"{STEP22}/dogrulama")
    f = d["data"] / "step22_verification.csv"
    if not f.exists():
        return []
    V = pd.read_csv(f)
    L = pd.read_csv(d["data"] / "step22_verification_lag.csv")
    J = json.loads((d["data"] / "step22_verification.json").read_text())["conditions"]
    cond = (f"val, ideal yapılandırma ({J['ideal']}) · sunulan {tr_int(J['n_served'])} ön açıklama, gerçek kritik "
            f"tutarsızlık {P(J['true_critical_rate'])} · TreeSHAP gerçekten hesaplandı (nthread 1, 500'lük toplu) · " + MACHINE)
    out = []
    fig, ax = plt.subplots(figsize=(11, 4.8))
    styles = {"random": ("o", SERIES[0]), "priority": ("s", SERIES[1]), "hybrid": ("D", SERIES[2])}
    for (st, sc), g in V.groupby(["strategy", "score"]):
        g = g.sort_values("rate")
        mk, c = styles[st]
        ls = {"-": "-", "margin_to_gate": "-", "boundary": ":", "combined": "--"}[sc]
        ax.plot(100 * g.cpu_ratio_to_full, 100 * g.uncorrected_share_of_served, marker=mk, color=c, ls=ls, ms=4,
                label=f"{st}" + ("" if sc == "-" else f" · {sc}"))
    ax.set_xlabel("Doğrulama CPU'su (tam doğrulamaya göre %)")
    ax.set_ylabel("Düzeltilmeden kalan kritik tutarsızlık\n(sunulanların %'si)")
    ax.legend(fontsize=7.5, ncol=2)
    tr_axis(ax, "x")
    tr_axis(ax, "y")
    p = d["figures"] / "F1_oran_strateji.png"
    finish(fig, p, "Doğrulama bütçesi nereye harcanmalı? CPU ↔ düzeltilmeden kalan yanlış ana neden", cond,
           _src(d, "step22_verification.csv"))
    out.append(p)
    H = V[V.strategy.isin(["random", "hybrid"]) & V.estimate.notna() & (V.rate > 0)]
    if len(H):
        fig, ax = plt.subplots(figsize=(10, 4.2))
        for (st, sc), g in H.groupby(["strategy", "score"]):
            g = g.sort_values("rate")
            ax.errorbar(g.rate + (0.01 if st == "hybrid" else 0), 100 * g.estimate,
                        yerr=[100 * (g.estimate - g.ci_lo), 100 * (g.ci_hi - g.estimate)], fmt="o-",
                        color=styles[st][1], capsize=3, ms=4, label=f"{st}" + ("" if sc == "-" else f" · {sc}"))
        ax.axhline(100 * J["true_critical_rate"], color=TEXT, ls="--", lw=1, label="gerçek oran")
        ax.set_xlabel("Doğrulama oranı")
        ax.set_ylabel("Rastgele kısımdan tahmin (%; Wilson %95 GA)")
        ax.legend(fontsize=7.5)
        tr_axis(ax, "x")
        tr_axis(ax, "y")
        p = d["figures"] / "F2_denetim_tahmini.png"
        finish(fig, p, "Denetim değeri: rastgele kısım tutarsızlık oranını yansız tahmin ediyor mu?", cond,
               _src(d, "step22_verification.csv"))
        out.append(p)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.barh(np.arange(len(L))[::-1], L.mean_s_wrong, color=SERIES[0])
    ax.set_yticks(np.arange(len(L))[::-1])
    ax.set_yticklabels(L.order)
    for yi, (_, r) in zip(np.arange(len(L))[::-1], L.iterrows()):
        ax.text(r.mean_s_wrong, yi, f" ort. {tr(r.mean_s_wrong, 1)} sn · ilk %10'da düzeltilen {P(r.share_wrong_fixed_in_first_10pct)}",
                va="center", fontsize=7.5)
    ax.set_xlabel("Yanlış ana nedenin düzeltilmesine kadar geçen süre (sn; ortalama)")
    ax.set_xlim(0, L.mean_s_wrong.max() * 1.9)
    tr_axis(ax, "x")
    p = d["figures"] / "F3_duzeltme_suresi.png"
    finish(fig, p, "Oran 1,0'da sıralama: riskliler önce doğrulanırsa yanlışlar ne kadar erken düzelir?",
           cond + f" · birikmiş doğrulamaların {tr_int(int(J['lag_capacity_per_s']))}/sn ile eridiği varsayımı (gösterge)",
           _src(d, "step22_verification_lag.csv"))
    out.append(p)
    rows = [[tr(r.rate, 2), r.strategy, r.score, tr_int(int(r.n_verified)), P(r.cpu_ratio_to_full), tr_int(int(r.caught_critical)),
             tr_int(int(r.uncorrected_critical)), P(r.uncorrected_share_of_requests, 2), P(r.estimate) if r.estimate == r.estimate else "—",
             ("evet" if r.ci_covers_true else "hayır") if r.ci_covers_true == r.ci_covers_true else "—"]
            for _, r in V.sort_values(["rate", "strategy", "score"], ascending=[False, True, True]).iterrows()]
    out += table(rows, ["Oran", "Strateji", "Puan", "Doğrulanan", "CPU", "Yakalanan", "Düzeltilmeyen", "Düzeltilmeyen\n(isteklerin)",
                        "Tahmin", "GA gerçeği\nkapsıyor"], d, "T1_oran_strateji", "Doğrulama oranı × strateji (val, ideal)",
                 cond, col_widths=[0.6, 1, 1.4, 1, 0.8, 1, 1.1, 1.2, 0.8, 1])
    _readme(d, "Adım 22 — Doğrulama oranı × strateji (K17, K27 #4)",
            "İdeal sistemde oran 1,0 sabit (yasal güvence); bu tarama bulgu. Üretim: `benchmark.ablation_extra verification`.",
            [("F1_oran_strateji.png", "CPU ↔ düzeltilmeden kalan kritik tutarsızlık, strateji ve puan başına"),
             ("F2_denetim_tahmini.png", "Rastgele kısımdan tutarsızlık oranı tahmini ve GA"),
             ("F3_duzeltme_suresi.png", "Oran 1,0'da FIFO ↔ öncelikli sıralamada düzeltme süresi")],
            [("T1_oran_strateji", "Bütün oran × strateji × puan satırları")],
            [("step22_verification.csv", "Oran × strateji × puan"), ("step22_verification_lag.csv", "Sıralama ↔ düzeltme süresi"),
             ("step22_verification.json", "Koşullar")])
    return out


def tohum() -> list:
    d = step_dirs(f"{STEP22}/model_tohumu")
    f = d["data"] / "step22_model_seeds.csv"
    if not f.exists():
        return []
    S = pd.read_csv(f).sort_values("seed")
    ba = step_dirs(f"{STEP22}/ideal_secim")["data"] / "step22_before_after.csv"
    if ba.exists() and 42 not in set(S.seed):                 # sistemin modeli (tohum 42) = ideal seçimin kendisi
        B = pd.read_csv(ba)
        v = B[(B.config.str.startswith("İdeal")) & (B.split == "val")].iloc[0]
        t = B[(B.config.str.startswith("İdeal")) & (B.split == "test")].iloc[0]
        from app.config import load_config
        cfg = load_config()
        rec = json.loads((cfg.path("artifacts_dir") / "model" / "decision_threshold.json").read_text())
        meta = json.loads((cfg.path("artifacts_dir") / "model" / "model_meta.json").read_text())
        ideal = json.loads((step_dirs(f"{STEP22}/ideal_secim")["data"] / "step22_ideal_selection.json").read_text())["ideal"]
        S = pd.concat([pd.DataFrame([{"seed": 42, "model_version": rec["model_version"], "val_served": v.served_rate,
                                      "auc_test": meta["auc"]["test"],
                                      "decision_threshold": rec["decision_threshold"],
                                      "t_accept": ideal["t_norm"]["accept"], "t_reject": ideal["t_norm"]["reject"],
                                      "gate_accept": ideal["gates"]["accept"], "gate_reject": ideal["gates"]["reject"],
                                      "val_critical": v.critical_discrepancy, "test_served": t.served_rate,
                                      "test_critical": t.critical_discrepancy, "test_critical_accept": t.critical_accept,
                                      "test_critical_reject": t.critical_reject}]), S], ignore_index=True)
    cond = "her tohumda bütün hat yeniden (model, Youden eşiği, öznitelik sıralaması, eşik araması, kapı; val) · test yalnızca rapor · " + MACHINE
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    x = np.arange(len(S))
    lab = [f"{'sistem (tohum 42)' if r.seed == 42 else f'tohum {r.seed}'}" for _, r in S.iterrows()]
    for k, (col, l) in enumerate((("val_served", "val"), ("test_served", "test"))):
        axes[0].bar(x + (k - 0.5) * 0.36, 100 * S[col], 0.36, color=SERIES[k], label=l)
        for xi, v in zip(x, S[col]):
            axes[0].text(xi + (k - 0.5) * 0.36, 100 * v + 0.6, P(v), ha="center", fontsize=7)
    for k, (col, l) in enumerate((("val_critical", "val"), ("test_critical", "test"))):
        axes[1].bar(x + (k - 0.5) * 0.36, 100 * S[col], 0.36, color=SERIES[k], label=l)
        for xi, v in zip(x, S[col]):
            axes[1].text(xi + (k - 0.5) * 0.36, 100 * v + 0.2, P(v), ha="center", fontsize=7)
    axes[1].axhline(25, color=TEXT, ls="--", lw=1)
    for ax, yl in zip(axes, ("Sunulan oran (%)", "Kritik tutarsızlık (%)")):
        ax.set_xticks(x)
        ax.set_xticklabels(lab, fontsize=8)
        ax.set_ylabel(yl)
        ax.legend(fontsize=8)
        tr_axis(ax, "y")
    axes[1].set_ylim(15, 30)
    p = d["figures"] / "F1_tohum_oynakligi.png"
    finish(fig, p, "Model yeniden eğitilince sistem metrikleri ne kadar oynuyor?", cond, _src(d, "step22_model_seeds.csv"))
    rows = [[l, r.model_version, F(r.auc_test, 4), F(r.decision_threshold, 4), 6 if r.seed == 42 else str(r.features).count("|") + 1,
             f"{T4(r.t_accept)} / {T4(r.t_reject)}", f"{F(r.gate_accept)} / {F(r.gate_reject)}", P(r.val_served), P(r.val_critical),
             P(r.test_served), P(r.test_critical), P(r.test_critical_accept), P(r.test_critical_reject)]
            for l, (_, r) in zip(lab, S.iterrows())]
    out = [p] + table(rows, ["Model", "Sürüm", "Test AUC", "Karar\neşiği", "d", "T onay / red", "g onay / red", "val\nkapsam",
                             "val\ntutars.", "test\nkapsam", "test\ntutars.", "test onay\ntutars.", "test red\ntutars."],
                      d, "T1_tohumlar", "Model tohumu oynaklığı (ideal yapılandırma ayarlarıyla)", cond,
                      col_widths=[1.3, 1.3, 0.8, 0.8, 0.4, 1.4, 1.1, 0.8, 0.8, 0.8, 0.8, 0.9, 0.9])
    _readme(d, "Adım 22 — Model yeniden eğitim oynaklığı (K27 #8)",
            "XGBoost random_state 43/44/45 ile bütün hat; sistemin modeli (42) değişmez. Üretim: `benchmark.ablation_extra seeds`.",
            [("F1_tohum_oynakligi.png", "Tohum başına val/test kapsam ve tutarsızlık")], [("T1_tohumlar", "Tohum başına bütün ayarlar")],
            [("step22_model_seeds.csv", "Tohum başına satır"), ("step22_model_seeds.json", "Koşullar")])
    return out


# ======================================================================== 5. sistem (Docker)
def sistem() -> list:
    from benchmark.reports_step22_system import sistem as _s
    return _s()


def step22() -> list:
    apply_style()
    out = []
    for fn in (bilesenler, ideal_secim, uzay, doygunluk, epsilon, toplu, dogrulama, tohum, sistem):
        out += fn()
    _root_readme()
    return out


def _root_readme():
    d = step_dirs(STEP22)
    subs = [("bilesenler", "Bileşen taramaları (çevrimdışı, val): d, öznitelik kolları, ölçek, havuz, sınır kapısı, kapı kuralı, birleşimler"),
            ("ideal_secim", "İdeal Fast-XAI'nin seçimi (K27 #1) ve adım 20 sistemiyle karşılaştırma (val, test)"),
            ("uzay_yontemleri", "Öznitelik uzaylarının A / B / D yöntemleriyle karşılaştırması"),
            ("doygunluk", "İndeks büyüklüğü ↔ isabet (spec §7.1)"), ("epsilon", "ε-yaklaşık arama (ideal indeks)"),
            ("toplu_islem", "Toplu TreeSHAP kazancı"), ("dogrulama", "Doğrulama oranı × strateji, düzeltme süresi"),
            ("model_tohumu", "Model yeniden eğitim oynaklığı"),
            ("sistem", "S1 / S2 / S3 yük karşılaştırması (Docker), geri basınç, Redis AOF, worker havuzu"),
            ("motor_tekrari", "K24 tekrarı: ideal indeksle motor ve leaf_size seçimi (adım 19 ölçümü; D8)")]
    lines = ["# Adım 22 — Bütün bileşen ve sistem karşılaştırmaları, ideal Fast-XAI", "",
             "Ayrıntılı anlatım: [ILERLEME.md → Adım 22](../../mdDosyalari/ILERLEME.md); kararlar K27 ve "
             "[verilenKararlarAdim22.md](../../mdDosyalari/verilenKararlarAdim22.md). Görseller: "
             "`.venv/bin/python -m benchmark.generate_reports step22`.", "",
             "| Alt klasör | Konu | Grafik | Tablo |", "|---|---|---|---|"]
    for s, t in subs:
        p = d["base"] / s
        nf = len(list(p.glob("figures/*.png"))) if p.exists() else 0
        nt = len(list(p.glob("tables/*.png"))) if p.exists() else 0
        lines.append(f"| [`{s}/`]({s}/README.md) | {t} | {nf} | {nt} |")
    (d["base"] / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for p in ("figures", "tables", "data"):           # kök klasörde yalnızca README
        q = d["base"] / p
        if q.exists() and not any(q.iterdir()):
            q.rmdir()
