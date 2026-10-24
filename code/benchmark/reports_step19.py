"""Adım 19 rapor görselleri — YALNIZCA kayıtlı veriden (results/step19_motor_karsilastirma/data/), ölçüm yapmaz.

  .venv/bin/python -m benchmark.generate_reports step19
Veri: benchmark/engine_compare.py.
"""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import NEUTRAL, SERIES, TEXT_2, apply_style, finish, plt, step_dirs, table, tr, tr_axis, tr_int
from benchmark.reports_step18 import _num, _treeshap_ms

STEP19 = "step19_motor_karsilastirma"


def _log_ticks(ax, ticks, digits=0):
    """Log eksende yalnızca verilen değerler, Türkçe biçimde (matplotlib'in 6×10¹ gösterimi yerine)."""
    from matplotlib.ticker import FixedLocator, NullFormatter, NullLocator
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr_int(int(round(v))) if v >= 1 and abs(v - round(v)) < 1e-9
                                                   else tr(v, max(digits, 1))))
ENG_LABEL = {"cpp_custom": "C++", "scipy": "scipy (sözleşme sarmalayıcısı)", "python_pure": "Saf Python",
             "scipy_raw": "Yalın cKDTree (referans, seçime girmez)"}
ENG_COLOR = {"cpp_custom": SERIES[0], "scipy": SERIES[1], "python_pure": NEUTRAL, "scipy_raw": SERIES[2]}
ENG_ORDER = ["cpp_custom", "scipy", "scipy_raw", "python_pure"]
TREE_LABEL = {"accept": "Onay ağacı", "reject": "Red ağacı"}
GROUPS = [("miss", "miss (eşik içinde\ncentroid yok)"), ("0-0.25", "hit, uzaklık\n< %25 eşik"),
          ("0.25-0.5", "%25–50"), ("0.5-0.75", "%50–75"), ("0.75-1", "%75–100")]

STEP19_DECISIONS = [
    ["Motor seçimi hangi ölçütle?", "Tekil sorgu p50 + p99 kısıtı",
     "API'nin yolu tekil sorgu; p99 diğerlerinden kötü olmamalı;\nparite %100 (adım 18). Spec §7.4: en düşük süre"],
    ["leaf_size taraması", "1–256; seçilen config'e yazılır",
     "leaf_size sonucu değiştirmez (parite), yalnızca hızı;\nsaf Python yalnızca 8, 32, 128"],
    ["Ek ölçümler", "Yalın cKDTree, hit/miss kırılımı,\nuçtan uca API, ε-yaklaşık arama",
     "Farkın kaynağı, dağılımın nedeni, kullanıcıya etkisi,\nhız ↔ doğruluk (sistem ε = 0 kalır)"],
    ["Hangi sorgularla?", "val ile seç, test ile raporla", "Veri kuralıyla tutarlı (K10/K15)"],
]
STEP19_BUGS: list = []      # ölçüm sonrası doldurulur (ILERLEME.md → adım 19 raporu ile aynı)


def load19(d):
    f = d["data"]
    rep = json.loads((f / "step19_engines.json").read_text())
    return (rep, pd.read_csv(f / "step19_single.csv.gz"), pd.read_csv(f / "step19_batch.csv"),
            pd.read_csv(f / "step19_queries.csv.gz"), pd.read_csv(f / "step19_build_memory.csv"),
            pd.read_csv(f / "step19_api.csv.gz"), pd.read_csv(f / "step19_epsilon.csv"))


def cond19(rep) -> str:
    c = rep["conditions"]
    return (f"d = {c['d']} · centroid: onay {tr_int(c['n_centroids']['accept'])}, red {tr_int(c['n_centroids']['reject'])} · "
            f"ε = {tr(c['epsilon_system'], 0)} · {c['cpp']['compiler']}, {c['cpp']['build_flags']} · scipy {c['scipy_version']} · "
            f"tekil sorgu {tr_int(c['params']['n_single'])}/ağaç, {c['params']['rounds']} tur · Apple M1, 8 GB")


def _group(rel):
    if np.isnan(rel):
        return "miss"
    return "0-0.25" if rel < 0.25 else "0.25-0.5" if rel < 0.5 else "0.5-0.75" if rel < 0.75 else "0.75-1"


def step19(dirs: dict | None = None) -> list:
    """dirs: None → results/step19_…; verilirse (adım 20 sonrası K24 tekrarı) o klasöre üretir."""
    apply_style()
    d = dirs or step_dirs(STEP19)
    rep, S, B, I, BM, A, E = load19(d)
    c, sel = rep["conditions"], rep["selection"]
    cond = cond19(rep)
    from benchmark.report_style import RESULTS_DIR
    src = f"Kaynak: results/{d['data'].relative_to(RESULTS_DIR).as_posix()}/"
    win, wleaf = sel["winner"], sel["leaf_size"]
    best_leaf = {e: v["leaf_size"] for e, v in sel["best_leaf_per_engine"].items()}
    raw_best = min((k for k in rep["single_val"] if k.startswith("scipy_raw/")),
                   key=lambda k: (rep["single_val"][k]["pooled"]["p50"], rep["single_val"][k]["pooled"]["p99"]))
    best_leaf["scipy_raw"] = int(raw_best.split("/")[1])
    out = []

    # F1 — leaf_size ↔ tekil p50 (val: seçim; test: rapor)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), sharey=True)
    for ax, split in zip(axes, ("val", "test")):
        summ = rep[f"single_{split}"]
        for e in ENG_ORDER:
            ks = sorted((k for k in summ if k.split("/")[0] == e), key=lambda k: int(k.split("/")[1]))
            xs = [int(k.split("/")[1]) for k in ks]
            ys = [summ[k]["pooled"]["p50"] for k in ks]
            ax.plot(xs, ys, marker="o", ms=4, color=ENG_COLOR[e], lw=1.6, ls="--" if e == "scipy_raw" else "-",
                    label=ENG_LABEL[e])
        if split == "val":
            y = summ[f"{win}/{wleaf}"]["pooled"]["p50"]
            ax.scatter([wleaf], [y], s=160, facecolor="none", edgecolor="black", lw=1.5, zorder=4)
            ax.annotate(f"seçilen: {ENG_LABEL[win]}, leaf_size {wleaf}\np50 {_num(y)} µs", (wleaf, y),
                        textcoords="data", xytext=(1.1, 2500), fontsize=8, va="center",
                        arrowprops=dict(arrowstyle="->", color=TEXT_2, lw=0.9))
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(c["leaf_grid"], [str(v) for v in c["leaf_grid"]])
        ax.set_xlabel("leaf_size")
        ax.set_title("val (seçim)" if split == "val" else "test (rapor)", loc="left", fontsize=10)
        ax.set_ylim(4, 12000)
        _log_ticks(ax, [5, 10, 20, 50, 100, 200, 500, 1000])
    axes[0].set_ylabel("Tekil sorgu p50 (µs, log)\niki ağaç birlikte")
    axes[1].legend(loc="upper right", fontsize=7.5, ncol=2)
    p = d["figures"] / "F1_leaf_size.png"
    finish(fig, p, "leaf_size taraması: hangi motor, hangi yaprak boyutunda en hızlı?", cond,
           src + "step19_single.csv.gz")
    out.append(p)

    # F2 — en iyi leaf_size'larında motorlar (test): birikimli dağılım, ağaç başına
    ts = _treeshap_ms()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), sharey=True)
    T = S[S.split == "test"]
    for ax, kind in zip(axes, ("accept", "reject")):
        for e in ENG_ORDER:
            us = np.sort(T[(T.tree == kind) & (T.engine == e) & (T.leaf_size == best_leaf[e])].ns.to_numpy() / 1e3)
            if not len(us):
                continue
            ax.plot(us, np.arange(1, len(us) + 1) / len(us), color=ENG_COLOR[e], lw=1.8,
                    ls="--" if e == "scipy_raw" else "-",
                    label=f"{ENG_LABEL[e].split(' (')[0]} (leaf {best_leaf[e]}): p50 {_num(np.median(us))} µs")
        if ts:
            ax.axvline(ts * 1e3, color=TEXT_2, ls=":", lw=1)
            ax.text(ts * 1e3, 0.05, f" TreeSHAP\n {tr(ts, 2)} ms", fontsize=8, color=TEXT_2)
        ax.set_xscale("log")
        ax.set_xlabel("Tekil sorgu süresi (µs, log)")
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        ax.legend(loc="upper left", fontsize=7.5)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr_int(int(v)) if v >= 1 else tr(v, 1)))
    axes[0].set_ylabel("Birikimli oran")
    tr_axis(axes[0])
    p = d["figures"] / "F2_motorlar_test.png"
    finish(fig, p, "Test sorgularında motorlar, her biri kendi en iyi leaf_size'ında (val'de seçildi)", cond,
           src + "step19_single.csv.gz")
    out.append(p)

    # F3 — toplu sorgu: leaf_size ↔ sorgu başına süre
    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    Bt = B[B.split == "test"].assign(us=lambda x: x.ns / 1e3 / x.n_queries)
    for e in ("cpp_custom", "scipy", "scipy_raw"):
        g = Bt[Bt.engine == e].groupby("leaf_size").us.median()
        ax.plot(g.index, g.values, marker="o", ms=4, color=ENG_COLOR[e], ls="--" if e == "scipy_raw" else "-",
                label=ENG_LABEL[e])
    ax.set_xscale("log", base=2)
    ax.set_xticks(c["leaf_grid"], [str(v) for v in c["leaf_grid"]])
    ax.set_yscale("log")
    ax.set_xlabel("leaf_size")
    ax.set_ylabel("Toplu sorguda sorgu başına\nsüre, medyan (µs, log)")
    _log_ticks(ax, [5, 10, 20, 40, 80])
    ax.legend(loc="upper right", fontsize=8)
    p = d["figures"] / "F3_toplu_sorgu.png"
    finish(fig, p, "Toplu sorgu (çevrimdışı yol): leaf_size ↔ sorgu başına süre",
           f"test, iki ağaç birlikte; {c['params']['batch_reps']} tekrar × {c['params']['rounds']} tur · " + cond,
           src + "step19_batch.csv")
    out.append(p)

    # F4 — hit / miss kırılımı (test, en iyi leaf_size'lar)
    J = T.merge(I[I.split == "test"][["tree", "q", "rel_distance"]], on=["tree", "q"], how="left")
    J["group"] = J.rel_distance.map(_group)
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    w = 0.2
    hb = {}
    for j, e in enumerate(ENG_ORDER):
        g = J[(J.engine == e) & (J.leaf_size == best_leaf[e])]
        vals = [np.median(g[g.group == k].ns) / 1e3 if (g.group == k).any() else np.nan for k, _ in GROUPS]
        hb[e] = vals
        ax.bar(np.arange(len(GROUPS)) + (j - 1.5) * w, vals, w, color=ENG_COLOR[e], edgecolor="white",
               hatch="//" if e == "scipy_raw" else None, label=ENG_LABEL[e])
    share = [(J[(J.engine == "cpp_custom") & (J.leaf_size == best_leaf["cpp_custom"])].group == k).mean() for k, _ in GROUPS]
    ax.set_xticks(range(len(GROUPS)), [f"{lab}\n(sorguların %{tr(100 * s)})" for (_, lab), s in zip(GROUPS, share)], fontsize=8)
    ax.set_yscale("log")
    ax.set_ylabel("Tekil sorgu p50 (µs, log)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr_int(int(v)) if v >= 1 else tr(v, 1)))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=7.5, ncol=2)
    p = d["figures"] / "F4_hit_miss.png"
    finish(fig, p, "Sorgu süresi neye bağlı? Miss ve eşik sınırına yakın sorgular daha çok dal geziyor",
           "Uzaklık: kareli mesafenin kökü / eşik (0 = centroid'in üstünde, 1 = eşik sınırı) · test · " + cond,
           src + "step19_single.csv.gz, step19_queries.csv.gz")
    out.append(p)

    # F5 — kurulum süresi ve bellek ↔ leaf_size
    med = BM.groupby(["tree", "engine", "leaf_size", "metric"]).value.median()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    for ax, metric, scale, lab, kind in ((axes[0], "build_seconds", 1e3, "Kurulum süresi (ms, onay ağacı)", "accept"),
                                         (axes[1], "rss_bytes_per_tree", 1 / 2 ** 20, "Bellek, RSS (MB, onay ağacı)", "accept")):
        for e in ENG_ORDER:
            try:
                g = med.loc[(kind, e, slice(None), metric)]
            except KeyError:
                continue
            xs = g.index.get_level_values("leaf_size")
            ax.plot(xs, g.values * scale, marker="o", ms=4, color=ENG_COLOR[e], ls="--" if e == "scipy_raw" else "-",
                    label=ENG_LABEL[e])
        ax.set_xscale("log", base=2)
        ax.set_xticks(c["leaf_grid"], [str(v) for v in c["leaf_grid"]])
        ax.set_yscale("log")
        ax.set_xlabel("leaf_size")
        ax.set_ylabel(lab)
    _log_ticks(axes[0], [5, 10, 20, 50, 100, 200, 500])
    axes[1].set_ylim(1, 80)
    _log_ticks(axes[1], [1, 2, 4, 8, 16, 32])
    axes[1].legend(loc="upper right", fontsize=7.5, ncol=2)
    p = d["figures"] / "F5_kurulum_bellek.png"
    finish(fig, p, "Kurulum süresi ve bellek ↔ leaf_size (indeks kurulumda bir kez kurulur)",
           f"Bellek: ayrı süreçte {c['params']['memory_copies']} kopya, RSS artışı / kopya · " + cond,
           src + "step19_build_memory.csv")
    out.append(p)

    # F6 — uçtan uca API: ilk yanıt
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    stage_lab = {"preliminary": "Önbellekten sunulan (ön açıklama)", "final": "Sunulamayan (senkron TreeSHAP)"}
    for ax, stage in zip(axes, ("preliminary", "final")):
        pcts = [50, 95, 99]
        for j, e in enumerate(("scipy", "cpp_custom")):
            v = A[(A.engine == e) & (A.stage == stage)].wall_ms
            q = np.percentile(v, pcts)
            xs = np.arange(3) + (j - 0.5) * 0.25
            ax.scatter(xs, q, s=70, color=ENG_COLOR[e], label=ENG_LABEL[e].split(" (")[0], zorder=3)
            for xx, qq in zip(xs, q):
                ax.text(xx, qq * 1.05, tr(qq, 2), ha="center", fontsize=8)
        ax.set_xticks(range(3), [f"p{x}" for x in pcts])
        ax.set_ylim(0, A[A.stage == stage].wall_ms.quantile(0.99) * 1.35)
        ax.set_ylabel("İlk yanıt (ms)")
        ax.set_title(stage_lab[stage], loc="left", fontsize=10)
        tr_axis(ax)
        ax.legend(loc="upper left", fontsize=8)
    cm = A.groupby(["engine", "stage"]).cache_ms.median()
    p = d["figures"] / "F6_api_etkisi.png"
    finish(fig, p, "Motor seçimi kullanıcının ilk yanıtını ne kadar değiştiriyor?",
           f"Servis içinden (sync, bellek deposu, HTTP yok), istek istek dönüşümlü; önbellek aşaması medyanı: scipy "
           f"{tr(cm[('scipy', 'preliminary')] * 1e3, 0)} µs, C++ {tr(cm[('cpp_custom', 'preliminary')] * 1e3, 0)} µs · "
           f"{tr_int(c['params']['api_requests'])} test isteği × {c['params']['api_rounds']} tur · leaf_size {wleaf}",
           src + "step19_api.csv.gz")
    out.append(p)

    # F7 — ε-yaklaşık arama: hız ↔ doğruluk
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    Eg = E.groupby(["engine", "eps"]).agg(n=("n", "sum"), p50=("single_p50_us", "mean"), changed=("centroid_changed", "sum"),
                                          served=("served_flip", "sum"), top1=("shown_top1_changed", "sum")).reset_index()
    for e in ("cpp_custom", "scipy"):
        g = Eg[Eg.engine == e]
        axes[0].plot(g.eps, g.p50, marker="o", color=ENG_COLOR[e], label=ENG_LABEL[e].split(" (")[0])
        axes[1].plot(g.eps, 100 * g.changed / g.n, marker="o", color=ENG_COLOR[e], label=f"{ENG_LABEL[e].split(' (')[0]}: centroid değişti")
        axes[1].plot(g.eps, 100 * g.served / g.n, marker="s", ls="--", color=ENG_COLOR[e], label=f"{ENG_LABEL[e].split(' (')[0]}: sunulma değişti")
    axes[0].set_ylabel("Tekil sorgu p50 (µs)")
    axes[0].set_yscale("log")
    _log_ticks(axes[0], [2, 3, 5, 10, 20, 40])
    axes[1].set_ylabel("Sorguların %'si (ε = 0'a göre)")
    tr_axis(axes[1])
    for ax in axes:
        ax.set_xlabel("ε")
        ax.set_xticks(c["eps_grid"], [tr(v, 2).rstrip("0").rstrip(",") for v in c["eps_grid"]])
        ax.legend(loc="best", fontsize=7.5)
    axes[0].set_title("Hız", loc="left", fontsize=10)
    axes[1].set_title("Kesin aramadan sapma", loc="left", fontsize=10)
    p = d["figures"] / "F7_epsilon.png"
    finish(fig, p, "ε-yaklaşık arama: ne kadar hız, ne kadar sapma? (sistem ε = 0 kalır)",
           f"test, ağaç başına {tr_int(c['params']['eps_queries'])} sorgu · leaf_size {wleaf} · " + cond,
           src + "step19_epsilon.csv")
    out.append(p)

    # F8 — turlar ve geçerlilik
    R = pd.DataFrame(c["rounds"])
    fig, ax = plt.subplots(figsize=(9, 3.8))
    labels = [f"{r.split} · tur {r['round'] + 1}" + (f" · deneme {r.attempt + 1}" if r.attempt else "") for _, r in R.iterrows()]
    ax.bar(range(len(R)), R.other_cpu_percent, 0.6, color=[SERIES[0] if v else SERIES[1] for v in R["valid"]])
    for i, v in enumerate(R.other_cpu_percent):
        ax.text(i, v + 0.4, tr(v), ha="center", fontsize=8)
    ax.axhline(18, color=TEXT_2, ls="--", lw=1)
    ax.text(len(R) - 0.5, 18, "geçerlilik sınırı", ha="right", va="bottom", fontsize=8, color=TEXT_2)
    ax.set_xticks(range(len(R)), labels, fontsize=8)
    ax.set_ylabel("Bizim dışımızdaki CPU\n(sistemin %'si)")
    ax.set_ylim(0, max(20, R.other_cpu_percent.max() * 1.3))
    ax.grid(axis="x", visible=False)
    tr_axis(ax)
    p = d["figures"] / "F8_turlar.png"
    finish(fig, p, "Ölçüm turlarının geçerliliği (adım 17 kuralı)",
           "Mavi: geçerli · turuncu: geçersiz (tekrarlandı) · her turdan önce soğuma + boşta CPU kapısı · " + cond,
           src + "step19_engines.json")
    out.append(p)

    # ---------------------------------------------------------------- tablolar
    rows = []
    for ch in sel["checks"]:
        b = sel["best_leaf_per_engine"][ch["engine"]]
        rows.append([ENG_LABEL[ch["engine"]], str(b["leaf_size"]), _num(b["p50"]), _num(b["p95"]), _num(b["p99"]),
                     "evet" if ch["p99_not_worse"] else "hayır", "SEÇİLDİ" if ch["engine"] == win else ""])
    rv = rep["single_val"][f"scipy_raw/{best_leaf['scipy_raw']}"]["pooled"]
    rows.append([ENG_LABEL["scipy_raw"], str(best_leaf["scipy_raw"]), _num(rv["p50"]), _num(rv["p95"]), _num(rv["p99"]), "—", "seçime girmez"])
    out += table(rows, ["Motor", "En iyi\nleaf_size", "p50 (µs)", "p95 (µs)", "p99 (µs)", "p99 diğerlerinden\nkötü değil", "Sonuç"],
                 d, "T1_secim", "Motor seçimi (val, iki ağaç birlikte, tekil sorgu)", sel["rule"],
                 col_widths=[2.8, 0.9, 0.9, 0.9, 0.9, 1.3, 1.1], align=["left"] + ["right"] * 6, highlight_rows=[0])
    rows = []
    st = rep["single_test"]
    for kind in ("accept", "reject"):
        base = st[f"scipy/{best_leaf['scipy']}"][kind]["p50"]
        for e in ENG_ORDER:
            q = st[f"{e}/{best_leaf[e]}"][kind]
            rows.append([TREE_LABEL[kind], ENG_LABEL[e].split(" (")[0], str(best_leaf[e]), _num(q["p50"]), _num(q["p95"]),
                         _num(q["p99"]), f"{tr(base / q['p50'], 2)}×", f"{_num(ts * 1e3 / q['p50'], 0)}×" if ts else "—"])
    out += table(rows, ["Ağaç", "Motor", "leaf_size", "p50 (µs)", "p95 (µs)", "p99 (µs)", "scipy /\nbu (p50)", "TreeSHAP /\nbu (p50)"],
                 d, "T2_test_raporu", "Test sorgularında motorlar (her biri val'de seçilen leaf_size'ında)", cond,
                 col_widths=[1.2, 1.7, 0.9, 0.9, 0.9, 0.9, 0.9, 1.0], align=["left", "left"] + ["right"] * 6)
    sv = rep["single_val"]
    rows = [[str(L)] + [_num(sv[f"{e}/{L}"]["pooled"]["p50"]) if f"{e}/{L}" in sv else "—" for e in ENG_ORDER]
            for L in c["leaf_grid"]]
    out += table(rows, ["leaf_size"] + [ENG_LABEL[e].split(" (")[0] for e in ENG_ORDER], d, "T3_leaf_size",
                 "leaf_size taraması: tekil sorgu p50 (µs), val, iki ağaç birlikte", cond,
                 col_widths=[1.0, 1.2, 1.2, 1.6, 1.2], align=["left"] + ["right"] * 4)
    rows = [[lab.replace("\n", " "), f"%{tr(100 * s)}"] + [_num(hb[e][i]) for e in ENG_ORDER]
            for i, ((_, lab), s) in enumerate(zip(GROUPS, share))]
    out += table(rows, ["Sorgu grubu", "Pay"] + [ENG_LABEL[e].split(" (")[0] for e in ENG_ORDER], d, "T4_hit_miss",
                 "Hit / miss kırılımı: tekil sorgu p50 (µs), test, en iyi leaf_size'lar", cond,
                 col_widths=[2.6, 0.8, 1.0, 1.0, 1.5, 1.1], align=["left"] + ["right"] * 5)
    rows = []
    for e in ENG_ORDER:
        L = best_leaf[e]
        rows.append([ENG_LABEL[e].split(" (")[0], str(L), _num(med.get(("accept", e, L, "build_seconds")) * 1e3),
                     _num(med.get(("reject", e, L, "build_seconds")) * 1e3),
                     _num(med.get(("accept", e, L, "rss_bytes_per_tree"), np.nan) / 2 ** 20, 2)])
    out += table(rows, ["Motor", "leaf_size", "Kurulum, onay (ms)", "Kurulum, red (ms)", "Bellek, onay (MB)"], d,
                 "T5_kurulum_bellek", "Kurulum ve bellek (en iyi leaf_size'larda)", cond,
                 col_widths=[1.6, 0.9, 1.4, 1.4, 1.4], align=["left"] + ["right"] * 4)
    rows = []
    for stage in ("preliminary", "final"):
        for e in ("scipy", "cpp_custom"):
            v = A[(A.engine == e) & (A.stage == stage)]
            q = np.percentile(v.wall_ms, [50, 95, 99])
            rows.append([stage_lab[stage], ENG_LABEL[e].split(" (")[0], tr_int(len(v)), tr(q[0], 3), tr(q[1], 3),
                         tr(q[2], 3), tr(v.cache_ms.median() * 1e3, 1)])
    same = A.pivot_table(index=["round", "i"], columns="engine", values="centroid_id", aggfunc="first")
    eq = ((same.cpp_custom == same.scipy) | (same.cpp_custom.isna() & same.scipy.isna())).mean()
    out += table(rows, ["Yol", "Motor", "İstek", "p50 (ms)", "p95 (ms)", "p99 (ms)", "Önbellek aşaması\nmedyan (µs)"], d,
                 "T6_api", f"Uçtan uca: ilk yanıt (servis içi, sync); iki motor aynı centroid: %{tr(100 * eq)}",
                 cond, col_widths=[2.6, 0.9, 0.8, 0.9, 0.9, 0.9, 1.3], align=["left", "left"] + ["right"] * 5)
    rows = [[r.engine if r.engine != "cpp_custom" else "C++", TREE_LABEL[r.tree], tr(r.eps, 2), _num(r.single_p50_us),
             f"%{tr(100 * r.centroid_changed / r.n)}", f"%{tr(100 * r.served_flip / r.n)}", tr_int(r.shown_top1_changed),
             tr(r.dist_ratio_max, 2)] for r in E.itertuples()]
    out += table(rows, ["Motor", "Ağaç", "ε", "p50 (µs)", "Centroid\ndeğişti", "Sunulma\ndeğişti", "Gösterilen ana\nneden değişti",
                        "En büyük mesafe\noranı (≤ (1+ε)²)"], d, "T7_epsilon",
                 "ε-yaklaşık arama: hız ve kesin aramadan sapma (test)", cond,
                 col_widths=[0.9, 1.2, 0.6, 0.9, 1.0, 1.0, 1.3, 1.5], align=["left", "left"] + ["right"] * 6)
    out += table(STEP19_DECISIONS, ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T8_kararlar",
                 "Adım 19 kararları (ILERLEME.md → K24)", col_widths=[2.0, 2.6, 3.9], align=["left"] * 3)
    if STEP19_BUGS:
        out += table(STEP19_BUGS, ["Hata / sorun", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T9_hata_kaydi",
                     "Adım 19'da bulunan ve düzeltilen sorunlar", col_widths=[2.8, 2.0, 2.0, 2.4], align=["left"] * 4)
    _readme19(d, rep, recheck=dirs is not None)
    if dirs is None:
        from benchmark.generate_reports import _results_index
        _results_index()
    return out


def _readme19(d, rep, recheck: bool = False):
    sel = rep["selection"]
    head = ("# Adım 20 sonrası — Motor karşılaştırmasının yeni indeksle tekrarı (K24): rapor çıktıları\n\n"
            "Adım 19'un ölçümü aynen, adım 20'de seçilen eşiklerle kurulan indeksle (centroid onay "
            f"{tr_int(rep['conditions']['n_centroids']['accept'])}, red {tr_int(rep['conditions']['n_centroids']['reject'])}). "
            "Adım 19'un kendi çıktıları: [`results/step19_motor_karsilastirma/`](../../step19_motor_karsilastirma/README.md). "
            "Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare step20`. "
            "Aşağıdaki açıklamalar adım 19 şablonundandır.\n\n---\n\n") if recheck else ""
    txt = head + f"""# Adım 19 — Üç yönlü KD-Tree motor karşılaştırması ve motor seçimi: rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.engine_compare` (ölçüm + bu çıktılar) ya da
yalnızca görseller için `.venv/bin/python -m benchmark.generate_reports step19`. Koşullar: {cond19(rep)}.
**Seçim (val):** {ENG_LABEL[sel['winner']]}, `leaf_size` {sel['leaf_size']} → `config.yaml` (engine.selected,
kdtree.leaf_size). Kısa rapor: [ILERLEME.md → Adım 19](../../mdDosyalari/ILERLEME.md), kararlar: K24.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_leaf_size.png` | leaf_size ↔ tekil sorgu p50, dört motor; val (seçim) ve test | Motor ve parametre seçimi |
| `F2_motorlar_test.png` | Test sorgularında motorların birikimli dağılımı (en iyi leaf_size'lar), TreeSHAP çizgisi | Ana sonuç |
| `F3_toplu_sorgu.png` | Toplu sorguda leaf_size ↔ sorgu başına süre | Çevrimdışı yol |
| `F4_hit_miss.png` | Miss ve eşiğe uzaklık gruplarına göre sorgu süresi | Dağılımın nedeni |
| `F5_kurulum_bellek.png` | Kurulum süresi ve bellek ↔ leaf_size | Maliyet |
| `F6_api_etkisi.png` | Uçtan uca ilk yanıt: scipy ↔ C++ (ön açıklama ve senkron yol) | Kullanıcıya etkisi |
| `F7_epsilon.png` | ε-yaklaşık arama: hız ve kesin aramadan sapma | Bulgu (sistem ε = 0) |
| `F8_turlar.png` | Ölçüm turlarının dış CPU'su ve geçerliliği | Yöntem |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_secim` | Motor başına en iyi leaf_size, p50/p95/p99 (val), p99 kısıtı, seçilen |
| `T2_test_raporu` | Test: ağaç × motor p50/p95/p99, scipy'ye ve TreeSHAP'a oran |
| `T3_leaf_size` | leaf_size × motor tekil p50 (val) |
| `T4_hit_miss` | Sorgu grubu × motor p50 |
| `T5_kurulum_bellek` | Kurulum ve bellek |
| `T6_api` | Uçtan uca ilk yanıt ve önbellek aşaması |
| `T7_epsilon` | ε × motor × ağaç: hız ve sapma |
| `T8_kararlar` | Adım 19 kararları |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step19_single.csv.gz` | Her tekil sorgu: küme, tur, ağaç, motor, leaf_size, sorgu, nanosaniye |
| `step19_batch.csv` | Toplu sorgu ölçümleri |
| `step19_queries.csv.gz` | Ölçülen sorguların sonucu (centroid, eşiğe göre uzaklık) |
| `step19_build_memory.csv` | Kurulum süresi, bellek, C++ ağaç yapısı (leaf_size başına) |
| `step19_api.csv.gz` | Uçtan uca: istek × motor (yol, süre, önbellek aşaması, centroid) |
| `step19_epsilon.csv` | ε deneyi |
| `step19_engines.json` | Özet, seçim ve koşullar (turlar, geçerlilik, sürümler, git commit) |
"""
    (d["base"] / "README.md").write_text(txt, encoding="utf-8")
