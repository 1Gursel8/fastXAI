"""Adım 18 rapor görselleri — YALNIZCA kayıtlı veriden (results/step18_cpp_kdtree/data/), ölçüm yapmaz (K19).

  .venv/bin/python -m benchmark.generate_reports step18
Veri: benchmark/cpp_check.py.
"""
import json

import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from benchmark.report_style import (NEUTRAL, RESULTS_DIR, SERIES, SURFACE, TEXT, TEXT_2, apply_style, finish, plt,
                                    step_dirs, table, tr, tr_axis, tr_int)

STEP18 = "step18_cpp_kdtree"
ENG_LABEL = {"cpp_custom": "C++ (bu adım)", "scipy": "scipy cKDTree", "python_pure": "Saf Python",
             "oracle": "Kaba kuvvet (oracle)"}
ENG_COLOR = {"cpp_custom": SERIES[0], "scipy": SERIES[1], "python_pure": NEUTRAL}
TREE_LABEL = {"accept": "Onay ağacı", "reject": "Red ağacı"}
FP_LABEL = {"off": "-ffp-contract=off\n(sistem)", "default": "bayrak yok\n(derleyici varsayılanı)",
            "fast": "-ffp-contract=fast"}

# Kararlar ve hata kaydı: ILERLEME.md → K22 ve adım 18 raporuyla aynı içerik (belge tablosu, ölçüm değil)
STEP18_DECISIONS = [
    ["C++ modülü nasıl derlensin?", "CMake (öneri ağacındaki gibi) +\ntek komutlu yardımcı (build_cpp)",
     "Proje önerisinin dosya ağacı; Docker'da (adım 21)\naynı komut"],
    ["Adım 18'de C++'a ne taşınsın?", "Yalnızca KD-Tree araması\n(kullanıcı sordu, öneri üzerine)",
     "Kümeleme kurulumda bir kez (~3,5 sn / ~24 sn kurulum);\nsorgu hızına etkisi yok. Gerekirse adım 22'de"],
    ["Ağaç noktaları nasıl tutsun?", "Kurulumda yaprak sırasına göre\nbir kez kopya (~2 MB)",
     "Yaprak taraması ardışık bellek okur; sorgular\nkopyasız; ağaç numpy dizisinden bağımsız"],
    ["Ölçüm ve çıktı planı", "Parite + derleme bayrağı + ilk hız\n+ çevrimdışı uyum",
     "Tam üç yönlü karşılaştırma adım 19'da"],
]
STEP18_BUGS = [
    ["Çevrimdışı uyumda kosinüs, RMSE ve göreli\nmesafe kayıtlı adım 13 dosyasıyla 'farklı'", "Kısa deneme ve ilk tam ölçüm\n(5.898 / 57.397 / 22.887 satır)",
     "Motor hatası sanılabilirdi;\nilk açıklama ('TreeSHAP yeniden\nhesaplandı') yanlıştı", "Kaynak pandas'ın hızlı CSV\nayrıştırıcısı (son hane): round_trip\nile okununca hepsi eşit"],
    ["'Bizim dışımızdaki CPU' negatif çıkıyordu", "Kısa deneme (tur 0,5 sn,\n0,25 sn'lik örnekler)",
     "Arka plan denetimi\nanlamsızdı", "Tur başı/sonu CPU süresi\nfarkıyla hesaplanıyor"],
    ["Bayraksız derlemede kareli mesafe son\nhanede farklı (FMA birleştirmesi)", "Ön deneme (ölçüm öncesi)",
     "Bit düzeyinde parite bozulur;\neşik sınırında hit/miss değişebilir", "-ffp-contract=off zorunlu;\nölçümle gösterildi (F3), test var"],
    ["conftest.py, cmake yoksa test\noturumunu çökertiyordu", "Adım sonrası kontrol",
     "Yeni makinede hiçbir test\nkoşmazdı", "Uyarı + C++ testleri atlanır;\nkod hatası yine yükseltilir"],
    ["Router parite testi global config'i\nhata durumunda geri yüklemiyordu", "Adım sonrası kontrol",
     "Sonraki testler yanlış motorla\nkoşabilirdi", "try/finally"],
]


def _num(v: float, digits: int = 1) -> str:
    """Türkçe sayı: binlik nokta, ondalık virgül (2311.8 → '2.311,8')."""
    whole, frac = f"{v:,.{digits}f}".split(".") if digits else (f"{v:,.0f}", "")
    whole = whole.replace(",", ".")
    return f"{whole},{frac}" if digits else whole


def load18(d):
    rep = json.loads((d["data"] / "step18_cpp.json").read_text())
    P = pd.read_csv(d["data"] / "step18_parity.csv.gz")
    F = pd.read_csv(d["data"] / "step18_fp_contract.csv")
    L = pd.read_csv(d["data"] / "step18_latency.csv.gz")
    B = pd.read_csv(d["data"] / "step18_build_memory.csv")
    O = pd.read_csv(d["data"] / "step18_offline_parity.csv")
    return rep, P, F, L, B, O


def cond18(rep) -> str:
    c = rep["conditions"]
    return (f"d = {c['d']} · centroid: onay {tr_int(c['n_centroids']['accept'])}, red {tr_int(c['n_centroids']['reject'])} · "
            f"leaf_size {c['leaf_size']} · ε = {tr(c['epsilon'], 0)} · {c['cpp']['compiler']}, {c['cpp']['build_flags']} · "
            f"scipy {c['scipy_version']} · Apple M1, 8 GB")


def _treeshap_ms() -> float | None:
    """Karşılaştırma çizgisi: acil hattaki tekil TreeSHAP p50 (adım 17'nin kayıtlı verisi)."""
    from benchmark.report_style import RESULTS_DIR as _RD, results_arm
    arm = results_arm()                                    # Docker kolunda aynı kolun verisi; yalnızca OKUR (klasör açmaz)
    p = (_RD / "step17_beat_sevkiyat" / arm if arm else _RD / "step17_beat_sevkiyat") / "data" / "step17_dispatch.json"
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    return float(r["by_condition"]["dogrulama_kapali"]["urgent_treeshap_ms"]["p50"])


def _flow(path, cond):
    fig, ax = plt.subplots(figsize=(11.5, 5.2))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0.2, 5.4)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#ffffff",
                                    ec=color, lw=1.6))
        ax.text(x + 0.15, y + h - 0.2, title, fontsize=9.5, fontweight="bold", color=TEXT, va="top")
        ax.text(x + 0.15, y + h - 0.52, body, fontsize=8.2, color=TEXT_2, va="top", linespacing=1.35)

    def arrow(x1, y1, x2, y2, label=None, dy=0.12):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.2, color=TEXT_2))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, fontsize=8, color=TEXT_2, ha="center")

    box(0.2, 2.9, 2.5, 2.2, "1. DualTreeRouter", "karara göre ağaç seçer\nmake_engine(\n engine.selected)\n(adım 19'a kadar scipy)", NEUTRAL)
    box(3.2, 2.9, 2.5, 2.2, "2. CppKDTreeEngine", "Python sarmalayıcı\n(app/core/kdtree_cpp.py)\nfloat32 + bitişik dizi,\nboyut denetimi", SERIES[0])
    box(6.2, 2.9, 2.3, 2.2, "3. pybind11", "_kdtree_cpp modülü\nkopyasız okuma\ntoplu sorguda\nGIL bırakılır", SERIES[0])
    box(9.0, 2.9, 2.3, 2.2, "4. C++ KDTree", "örtük ağaç (düğüm dizisi)\nyaprak sırasında noktalar\ndouble, sütun sırası\neşitlik: küçük indeks", SERIES[0])
    box(4.6, 0.4, 6.7, 1.8, "Derleme (bir kez)", "python -m app.core.build_cpp → CMake + pybind11\n-O3 -ffp-contract=off -fno-fast-math\n→ app/core/_kdtree_cpp*.so (git'te değil)", NEUTRAL)
    box(0.2, 0.4, 2.5, 1.8, "Yedek (spec §3.3)", "modül yoksa ya da\nFASTXAI_USE_CPP=0\n→ scipy motoru", SERIES[1])
    arrow(2.7, 4.0, 3.2, 4.0)
    arrow(5.7, 4.0, 6.2, 4.0)
    arrow(8.5, 4.0, 9.0, 4.0)
    arrow(7.95, 2.2, 7.35, 2.9, "derlenmiş modül", dy=-0.05)
    arrow(1.45, 2.9, 1.45, 2.2)
    finish(fig, path, "C++ KD-Tree motoru: çağrı yolu ve derleme (adım 18)",
           "Sözleşme Python motorlarıyla birebir aynı (K13): aynı girdi → aynı centroid ve aynı kareli mesafe.",
           "Kod: core_cpp/ (CMakeLists.txt, include/kd_tree.h, src/kd_tree.cpp, bindings.cpp), app/core/kdtree_cpp.py, "
           "app/core/build_cpp.py · " + cond)


def step18() -> list:
    apply_style()
    d = step_dirs(STEP18)
    rep, P, F, L, B, O = load18(d)
    c = rep["conditions"]
    cond = cond18(rep)
    from benchmark.report_style import src_note
    src = src_note(STEP18)
    out = []

    p = d["figures"] / "F1_cagri_yolu.png"
    _flow(p, cond)
    out.append(p)

    # F2 — parite: oracle ile bit düzeyinde aynı sonuç, grup × motor
    par = rep["parity"]
    groups = list(par)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(groups))
    w = 0.26
    for j, e in enumerate(("cpp_custom", "scipy", "python_pure")):
        vals = [100 * par[g][e]["sq_bitwise_equal"] / par[g][e]["n"] for g in groups]
        ax.bar(x + (j - 1) * w, vals, w, color=ENG_COLOR[e], edgecolor="white", label=ENG_LABEL[e])
        for xi, g in zip(x, groups):
            ax.text(xi + (j - 1) * w, 101, tr_int(par[g][e]["n"]), ha="center", fontsize=7, rotation=90, va="bottom")
    ax.set_xticks(x, [f"{g.split('/')[0]} · {TREE_LABEL[g.split('/')[1]]}\n(%{tr(100 * par[g]['hit_rate'])} hit)" for g in groups])
    ax.set_ylabel("Oracle ile aynı indeks ve aynı\nkareli mesafe (bit düzeyinde, %)")
    ax.set_ylim(0, 125)
    ax.set_yticks([0, 25, 50, 75, 100])
    tr_axis(ax)
    ax.legend(loc="lower right")
    n_all = sum(par[g]["cpp_custom"]["n"] for g in groups)
    p = d["figures"] / "F2_parite.png"
    finish(fig, p, f"Parite: {tr_int(n_all)} gerçek sorguda üç motor da oracle ile bit düzeyinde aynı",
           "Çubuk üstü: karşılaştırılan sorgu sayısı · val + test, modelin kararına göre kendi ağacına · " + cond,
           src + "step18_parity.csv.gz")
    out.append(p)

    # F3 — derleme bayrağı: FMA birleştirmesi mesafeyi değiştiriyor
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, kind in zip(axes, ("accept", "reject")):
        g = F[F.tree == kind].set_index("variant").loc[["off", "default", "fast"]]
        cols = [SERIES[0], SERIES[1], SERIES[1]]
        ax.bar(range(3), g.sq_mismatch, 0.55, color=cols, edgecolor="white")
        for i, (v, r) in enumerate(g.iterrows()):
            lab = f"{tr_int(int(r.sq_mismatch))} sorgu" + (f"\nen büyük fark\n{r.max_abs_diff:.1e}".replace(".", ",") if r.sq_mismatch else "")
            ax.text(i, r.sq_mismatch + max(g.sq_mismatch.max(), 1) * 0.04, lab, ha="center", fontsize=8)
        ax.set_xticks(range(3), [FP_LABEL[v] for v in g.index], fontsize=8)
        ax.set_ylim(0, max(g.sq_mismatch.max(), 1) * 1.5)
        ax.set_title(f"{TREE_LABEL[kind]} ({tr_int(int(g.n.iloc[0]))} test sorgusu; indeks farkı "
                     f"{int(g.idx_mismatch.sum())}, hit farkı {int(g.hit_mismatch.sum())})", loc="left", fontsize=9.5)
        ax.set_ylabel("Kareli mesafesi oracle'dan\nfarklı sorgu sayısı")
        tr_axis(ax)
    p = d["figures"] / "F3_derleme_bayragi.png"
    finish(fig, p, "Neden -ffp-contract=off? Bayraksız derlemede mesafe son hanede değişiyor",
           "Derleyici 's += diff·diff'i tek FMA komutuna birleştirince ara sonuç yuvarlanmıyor; bulunan centroid aynı "
           "kalsa da bit düzeyinde parite bozuluyor ve eşik sınırındaki bir sorguda hit/miss kararı değişebilir. " + cond,
           src + "step18_fp_contract.csv")
    out.append(p)

    # F4 — tekil sorgu gecikmesi (API yolu): birikimli dağılım, ağaç başına
    ts = _treeshap_ms()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), sharey=True)
    S = L[L["mode"] == "single"]
    for ax, kind in zip(axes, ("accept", "reject")):
        for e in ("cpp_custom", "scipy", "python_pure"):
            us = np.sort(S[(S.tree == kind) & (S.engine == e)].ns.to_numpy() / 1e3)
            ax.plot(us, np.arange(1, len(us) + 1) / len(us), color=ENG_COLOR[e], lw=1.8,
                    label=f"{ENG_LABEL[e]}: p50 {_num(np.percentile(us, 50))} µs")
        if ts:
            ax.axvline(ts * 1e3, color=TEXT_2, ls="--", lw=1)
            ax.text(ts * 1e3, 0.05, f" TreeSHAP\n {tr(ts, 2)} ms", fontsize=8, color=TEXT_2)
        ax.set_xscale("log")
        ax.set_xlabel("Sorgu süresi (µs, log)")
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        ax.legend(loc="upper left", fontsize=8)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr_int(int(v)) if v >= 1 else tr(v, 1)))
    axes[0].set_ylabel("Birikimli oran")
    tr_axis(axes[0])
    p = d["figures"] / "F4_tekil_sorgu.png"
    finish(fig, p, "Tekil sorgu (API'nin yolu): C++ motoru scipy'den ve saf Python'dan ne kadar hızlı?",
           f"Python'dan çağrı dahil (sarmalayıcı + pybind11) · {c['params']['rounds']} tur, motorlar dönüşümlü · "
           "TreeSHAP çizgisi: acil hattaki tekil TreeSHAP p50 (adım 17) · " + cond,
           src + "step18_latency.csv.gz")
    out.append(p)

    # F5 — tekil ↔ toplu sorgu başına süre (p50), motor × ağaç
    lat = rep["latency"]
    fig, ax = plt.subplots(figsize=(10, 4.3))
    combos = [("cpp_custom", "single"), ("cpp_custom", "batch"), ("scipy", "single"), ("scipy", "batch")]
    x = np.arange(2)
    w = 0.2
    for j, (e, m) in enumerate(combos):
        vals = [lat[f"{k}/{e}/{m}"]["p50_us"] for k in ("accept", "reject")]
        ax.bar(x + (j - 1.5) * w, vals, w, color=ENG_COLOR[e], alpha=1.0 if m == "single" else 0.55, edgecolor="white",
               label=f"{ENG_LABEL[e]} · {'tekil' if m == 'single' else 'toplu'}")
        for xi, v in zip(x, vals):
            ax.text(xi + (j - 1.5) * w, v + 1, tr(v, 1), ha="center", fontsize=8)
    ax.set_xticks(x, [TREE_LABEL[k] for k in ("accept", "reject")])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Sorgu başına süre, p50 (µs)")
    ax.set_ylim(0, max(lat[f"{k}/{e}/{m}"]["p50_us"] for k in ("accept", "reject") for e, m in combos) * 1.25)
    tr_axis(ax)
    ax.legend(loc="upper right", ncol=2, fontsize=8)
    p = d["figures"] / "F5_tekil_toplu.png"
    finish(fig, p, "Tekil ve toplu sorguda sorgu başına süre",
           f"Toplu: {tr_int(c['params']['latency_queries'])} sorgu tek çağrıda (çevrimdışı yol), {c['params']['batch_reps']} tekrar × "
           f"{c['params']['rounds']} tur; tekil: Python döngüsünden tek tek çağrı (API yolu) · " + cond,
           src + "step18_latency.csv.gz")
    out.append(p)

    # F6 — kurulum süresi ve bellek
    med = B.groupby(["tree", "engine", "metric"]).value.median()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, metric, scale, lab in ((axes[0], "build_seconds", 1e3, "Kurulum süresi (ms, medyan)"),
                                   (axes[1], "rss_bytes_per_tree", 1 / 2 ** 20, "Ağaç başına bellek (MB, RSS artışı)")):
        x = np.arange(2)
        for j, e in enumerate(("cpp_custom", "scipy", "python_pure")):
            vals = [med.get((k, e, metric), np.nan) * scale for k in ("accept", "reject")]
            ax.bar(x + (j - 1) * 0.26, vals, 0.26, color=ENG_COLOR[e], edgecolor="white", label=ENG_LABEL[e])
            for xi, v in zip(x, vals):
                ax.text(xi + (j - 1) * 0.26, v * 1.15 if ax.get_yscale() == "log" else v, tr(v, 1), ha="center",
                        va="bottom", fontsize=8)
        ax.set_yscale("log")
        ax.set_xticks(x, [TREE_LABEL[k] for k in ("accept", "reject")])
        ax.set_ylabel(lab)
        ax.legend(loc="upper right", fontsize=8)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr(v, 2).rstrip("0").rstrip(",")))
    cb = {k: med.get((k, "cpp_custom", "memory_bytes"), np.nan) / 2 ** 20 for k in ("accept", "reject")}
    p = d["figures"] / "F6_kurulum_bellek.png"
    finish(fig, p, "Kurulum süresi ve bellek (indeks kurulumda bir kez kurulur)",
           f"Bellek: ayrı süreçte {c['params']['memory_copies']} kopya kurulup RSS artışı / kopya; C++ ağacının kendi "
           f"saydığı bellek: onay {tr(cb['accept'], 2)} MB, red {tr(cb['reject'], 2)} MB · log ölçek · " + cond,
           src + "step18_build_memory.csv")
    out.append(p)

    # F7 — tur başına p50 (tekrarlanabilirlik)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0), sharey=False)
    for ax, kind in zip(axes, ("accept", "reject")):
        for j, e in enumerate(("cpp_custom", "scipy")):
            for m, mk in (("single", "o"), ("batch", "s")):
                v = lat[f"{kind}/{e}/{m}"]["round_p50_us"]
                ax.plot(range(len(v)), v, marker=mk, color=ENG_COLOR[e], lw=1.2, ls="-" if m == "single" else "--",
                        label=f"{ENG_LABEL[e]} · {'tekil' if m == 'single' else 'toplu'}")
        ax.set_xticks(range(c["params"]["rounds"]), [f"tur {i + 1}" for i in range(c["params"]["rounds"])])
        ax.set_ylabel("p50 (µs / sorgu)")
        ax.set_ylim(0, max(max(lat[f"{kind}/{e}/{m}"]["round_p50_us"]) for e in ("cpp_custom", "scipy")
                           for m in ("single", "batch")) * 1.45)
        ax.set_title(TREE_LABEL[kind], loc="left", fontsize=10)
        tr_axis(ax)
    axes[0].legend(loc="upper right", fontsize=7.5, ncol=2)
    rounds = c["rounds"]
    p = d["figures"] / "F7_turlar.png"
    finish(fig, p, "Turlar arasında tutarlılık (sıra etkisi denetimi: motorlar dönüşümlü)",
           "Bizim dışımızdaki CPU (tur başına): " + ", ".join(f"%{tr(r['other_cpu_percent'])}" for r in rounds) +
           " · " + cond, src + "step18_latency.csv.gz")
    out.append(p)

    # ---------------------------------------------------------------- tablolar
    rows = []
    for g in groups:
        sp, kd = g.split("/")
        r = [sp, TREE_LABEL[kd], tr_int(par[g]["n"]), f"%{tr(100 * par[g]['hit_rate'])}"]
        for e in ("cpp_custom", "scipy", "python_pure"):
            q = par[g][e]
            r.append(f"{tr_int(q['idx_equal'])} / {tr_int(q['sq_bitwise_equal'])} / {tr_int(q['n'])}")
        rows.append(r)
    out += table(rows, ["Küme", "Ağaç", "Sorgu", "Hit", "C++: aynı indeks /\naynı mesafe / n", "scipy", "Saf Python"],
                 d, "T1_parite", "Parite: oracle (kaba kuvvet) ile karşılaştırma, bit düzeyinde", cond,
                 col_widths=[0.8, 1.2, 0.9, 0.8, 2.2, 2.2, 2.2], align=["left", "left"] + ["right"] * 5)
    out += table([[FP_LABEL[r.variant].replace("\n", " "), TREE_LABEL[r.tree], tr_int(r.n), tr_int(r.idx_mismatch),
                   tr_int(r.sq_mismatch), tr_int(r.hit_mismatch),
                   "0" if not r.max_abs_diff else f"{r.max_abs_diff:.1e}".replace(".", ",")] for r in F.itertuples()],
                 ["Derleme", "Ağaç", "Sorgu", "İndeks\nfarkı", "Mesafe\nfarkı", "Hit/miss\nfarkı", "En büyük\nmesafe farkı"],
                 d, "T2_derleme_bayragi", "Derleme bayrağının parite üzerindeki etkisi (test sorguları, oracle'a göre)", cond,
                 col_widths=[2.6, 1.2, 0.9, 0.8, 0.8, 0.9, 1.1], align=["left", "left"] + ["right"] * 5)
    rows = []
    for kind in ("accept", "reject"):
        base = lat[f"{kind}/scipy/single"]["p50_us"]
        for e, m in (("cpp_custom", "single"), ("scipy", "single"), ("python_pure", "single"),
                     ("cpp_custom", "batch"), ("scipy", "batch")):
            q = lat[f"{kind}/{e}/{m}"]
            rows.append([TREE_LABEL[kind], ENG_LABEL[e], "tekil" if m == "single" else "toplu",
                         _num(q["p50_us"]), _num(q["p95_us"]), _num(q["p99_us"]),
                         f"{tr(base / q['p50_us'], 2)}×" if m == "single" else "—",
                         f"{tr(ts * 1e3 / q['p50_us'], 0)}×" if ts else "—"])
    out += table(rows, ["Ağaç", "Motor", "Yol", "p50 (µs)", "p95 (µs)", "p99 (µs)", "scipy tekil /\nbu (p50)",
                        "TreeSHAP /\nbu (p50)"], d, "T3_gecikme",
                 "Sorgu başına süre (tekil: Python'dan tek tek çağrı; toplu: tek çağrıda bütün sorgular)", cond,
                 col_widths=[1.2, 1.7, 0.7, 0.9, 0.9, 0.9, 1.1, 1.1], align=["left", "left", "left"] + ["right"] * 5,
                 highlight_rows=[0, 5])
    rows = []
    for kind in ("accept", "reject"):
        for e in ("cpp_custom", "scipy", "python_pure"):
            rows.append([TREE_LABEL[kind], ENG_LABEL[e], _num(med.get((kind, e, "build_seconds")) * 1e3),
                         tr(med.get((kind, e, "rss_bytes_per_tree")) / 2 ** 20, 2),
                         tr(med.get((kind, e, "memory_bytes"), np.nan) / 2 ** 20, 2) if e == "cpp_custom" else "—",
                         tr_int(int(med.get((kind, e, "node_count")))) if e == "cpp_custom" else "—",
                         str(int(med.get((kind, e, "max_depth")))) if e == "cpp_custom" else "—"])
    out += table(rows, ["Ağaç", "Motor", "Kurulum\n(ms)", "Bellek, RSS\n(MB)", "Bellek, ağacın\nsaydığı (MB)",
                        "Düğüm", "Derinlik"], d, "T4_kurulum_bellek", "Kurulum süresi, bellek ve ağaç yapısı", cond,
                 col_widths=[1.2, 1.7, 0.9, 1.1, 1.3, 0.8, 0.8], align=["left", "left"] + ["right"] * 5)
    os_ = rep["offline_parity"]
    rows = []
    for col in O.column.unique():
        a = O[(O.column == col) & (O.comparison == "cpp_vs_scipy_same_process")].iloc[0]
        b = O[(O.column == col) & (O.comparison == "cpp_vs_step13_file")].iloc[0]
        md = b.max_abs_diff
        rows.append([col, f"{tr_int(int(a.equal))} / {tr_int(int(a.n))}", f"{tr_int(int(b.equal))} / {tr_int(int(b.n))}",
                     "—" if pd.isna(md) else ("0" if md == 0 else f"{md:.1e}".replace(".", ","))])
    out += table(rows, ["Sütun", "C++ = scipy\n(aynı süreç)", "C++ = adım 13\ndosyası", "Dosyayla en\nbüyük fark"],
                 d, "T5_cevrimdisi_uyum",
                 f"Çevrimdışı değerlendirme (adım 13, test) C++ ile: sunulan %{tr(100 * os_['served_rate']['cpp_custom'])}",
                 "Kayıtlı dosya float_precision='round_trip' ile okunuyor: pandas'ın varsayılan ayrıştırıcısı son hanede "
                 "1 birim hata yapıyordu (ilk ölçümde görünen 'farkların' tamamı buydu).", col_widths=[1.6, 1.6, 1.6, 1.3],
                 align=["left"] + ["right"] * 3)
    out += table([["-O3", "En iyileştirme"],
                  ["-ffp-contract=off", "ZORUNLU: FMA birleştirmesi yok → mesafe Python motorlarıyla bit düzeyinde aynı (F3)"],
                  ["-fno-fast-math", "İşlem sırası ve IEEE davranışı korunur"],
                  ["-march=native yok", "Docker'da (adım 21, linux/arm64) aynı biçimde derlenebilsin"],
                  ["-flto (pybind11)", "pybind11'in Release varsayılanı (bağlama zamanı en iyileştirme)"],
                  ["double biriktirici", "K13 kanonik mesafe (spec'teki float toplam yerine)"],
                  ["Toplu sorguda GIL bırakılır", "Hesap sırasında diğer Python iş parçacıkları çalışabilir"],
                  ["Tek iş parçacığı", "scipy (workers=1) ile adil karşılaştırma; paralellik adım 19+"]],
                 ["Ayar", "Neden"], d, "T6_derleme_ayarlari", f"Derleme ve çalışma ayarları ({c['cpp']['compiler']})",
                 col_widths=[2.2, 6.4], align=["left", "left"])
    out += table(STEP18_DECISIONS, ["Soru", "Karar", "Gerekçe"], d, "T7_kararlar",
                 "Adım 18 kararları (ILERLEME.md → K22)", col_widths=[2.2, 2.6, 3.8], align=["left"] * 3)
    out += table(STEP18_BUGS, ["Hata / sorun", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T8_hata_kaydi",
                 "Adım 18'de bulunan ve düzeltilen sorunlar", col_widths=[2.8, 2.0, 2.0, 2.4], align=["left"] * 4)
    _readme18(d, rep)
    from benchmark.generate_reports import _results_index
    _results_index()
    return out


def _readme18(d, rep):
    txt = f"""# Adım 18 — C++ KD-Tree motoru ve pybind11: rapor çıktıları

Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.cpp_check` (ölçüm + bu çıktılar) ya da
yalnızca görseller için `.venv/bin/python -m benchmark.generate_reports step18`. Koşullar: {cond18(rep)}.
Kısa rapor: [ILERLEME.md → Adım 18](../../mdDosyalari/ILERLEME.md), kararlar: K22. Tam üç yönlü motor
karşılaştırması (p50/p95/p99, `leaf_size` taraması, `engine.selected`) adım 19'da.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_cagri_yolu.png` | Router → Python sarmalayıcı → pybind11 → C++ ağaç; derleme ve yedek yol | Yöntem / mimari |
| `F2_parite.png` | val + test sorgularında üç motorun oracle ile bit düzeyinde uyumu | Doğrulama: spec'in parite şartı |
| `F3_derleme_bayragi.png` | -ffp-contract=off ↔ derleyici varsayılanı ↔ fast: mesafesi farklı çıkan sorgular | Bulgu: neden bu bayrak |
| `F4_tekil_sorgu.png` | Tekil sorgu süresinin birikimli dağılımı, üç motor, TreeSHAP çizgisi | İlk hız ölçümü |
| `F5_tekil_toplu.png` | Tekil ↔ toplu sorguda sorgu başına süre | Çağrı ek yükü |
| `F6_kurulum_bellek.png` | Kurulum süresi ve ağaç başına bellek | Maliyet |
| `F7_turlar.png` | Tur başına p50 ve dış CPU | Ölçüm tutarlılığı |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_parite` | Küme × ağaç: motor başına aynı indeks / aynı mesafe / n |
| `T2_derleme_bayragi` | Bayrak × ağaç: indeks, mesafe, hit farkı |
| `T3_gecikme` | p50 / p95 / p99, scipy'ye ve TreeSHAP'a oran |
| `T4_kurulum_bellek` | Kurulum süresi, bellek, düğüm sayısı, derinlik |
| `T5_cevrimdisi_uyum` | Çevrimdışı değerlendirme: C++ = scipy (aynı süreç), C++ = adım 13 dosyası |
| `T6_derleme_ayarlari` | Derleme bayrakları ve nedenleri |
| `T7_kararlar` | Adım 18 kararları |
| `T8_hata_kaydi` | Bulunan ve düzeltilen sorunlar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step18_parity.csv.gz` | Her sorgu: küme, ağaç, motor başına indeks ve kareli mesafe (saf Python'da −2 = ölçülmedi) |
| `step18_fp_contract.csv` | Bayrak × ağaç: farklı çıkan sorgu sayıları, en büyük fark |
| `step18_latency.csv.gz` | Her ölçüm: tur, ağaç, motor, yol, nanosaniye, sorgu sayısı |
| `step18_build_memory.csv` | Kurulum süreleri (tekrarlı), bellek, ağaç yapısı |
| `step18_offline_parity.csv` | Çevrimdışı değerlendirme sütun sütun eşitlik |
| `step18_cpp.json` | Özet ve koşullar (derleyici, bayraklar, sürümler, turlar ve dış CPU, git commit) |
"""
    (d["base"] / "README.md").write_text(txt, encoding="utf-8")
