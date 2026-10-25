"""Adım 9, 13 ve 15'in rapor görselleri (adım 16 sonrası, kullanıcı isteği) — yalnızca results/<adım>/data/'dan.

Veri kaynakları:
  step09: benchmark.hypothesis_test (yeniden çalıştırıldı; sonuçlar eski raporla birebir aynı)
  step13: benchmark.export_results step13 (artifacts/reports'tan kopya; provenance.json)
  step15: benchmark.export_results step15 + benchmark.worker_pool_check (havuz karşılaştırması)
"""
import gzip
import json

import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from benchmark.report_style import (NEUTRAL, SEQ_BLUE, SERIES, SURFACE, TEXT, TEXT_2, apply_style, finish, plt,
                                    step_dirs, table, tr, tr_axis, tr_int)

EXTRA = ["#eda100", "#e87ba4"]           # paletin 4. ve 5. dilimi (yalnızca yığılmış çubuklarda, sabit sırayla)
class _Src:
    """Kaynak notu: verinin gerçek yolu (Docker kolunda da doğru; report_style.src_note)."""

    @staticmethod
    def format(slug: str, f: str) -> str:
        from benchmark.report_style import src_note
        return src_note(slug, f)


SRC = _Src()


def _pct(v, d=1):
    return f"%{tr(100 * v, d)}"


def _bar_labels(ax, xs, vals, fmt, dy=0.8, **kw):
    for x, v in zip(xs, vals):
        ax.text(x, v + dy, fmt(v), ha="center", va="bottom", fontsize=8.5, color=TEXT,
                bbox=dict(fc=SURFACE, ec="none", pad=1.0), **kw)


def _readme(d, title, intro, figs, tabs, data):
    lines = [f"# {title}", "", intro, "", "## Grafikler (`figures/`)", "", "| Dosya | Ne gösteriyor | Raporda |",
             "|---|---|---|"] + [f"| `{a}` | {b} | {c} |" for a, b, c in figs]
    lines += ["", "## Tablolar (`tables/`, her biri PNG + Markdown)", "", "| Dosya | İçerik |", "|---|---|"]
    lines += [f"| `{a}` | {b} |" for a, b in tabs]
    lines += ["", "## Veri (`data/`)", "", "| Dosya | İçerik |", "|---|---|"] + [f"| `{a}` | {b} |" for a, b in data]
    (d["base"] / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _bin_label(lo, hi):
    if hi is None:
        return f"> {tr(lo, 2).rstrip('0').rstrip(',')}"
    f = lambda v: tr(v, 2).rstrip("0").rstrip(",") if v else "0"  # noqa: E731
    return f"{f(lo)}–{f(hi)}"


# ============================================================================ ADIM 9
def step09() -> list:
    apply_style()
    slug = "step09_hipotez_testi"
    d = step_dirs(slug)
    rep = json.loads((d["data"] / "step09_hypothesis_report.json").read_text())
    pairs = pd.read_csv(d["data"] / "step09_random_pairs.csv.gz")
    nn = pd.read_csv(d["data"] / "step09_local_nn.csv")
    A, B, C, D = rep["A_random_pairs"], rep["B_local_nearest_neighbor"], rep["C_top1_diagnosis"], rep["D_stratified_pairs"]
    thr = rep["threshold_real"]
    cond = (f"Test kümesi · d = {rep['d']} öznitelik · eşik {tr(thr, 3)} (t_norm {tr(rep['threshold_normalized'], 2)} · √d) · "
            f"model {rep['model_version']}")
    out = []

    # F1 — A: rastgele çiftler (spec §7.2 saçılım grafiği)
    titles = {"all": "Tüm test", "near_boundary": "Karar sınırına yakın", "far_from_boundary": "Sınırdan uzak"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("b", SEQ_BLUE[:])
    for ax, (g, name) in zip(axes, titles.items()):
        sub = pairs[pairs.group == g]
        hb = ax.hexbin(sub.distance, sub.cosine, gridsize=36, cmap=cmap, mincnt=1, linewidths=0)
        ax.axvline(thr, color=SERIES[1], lw=1.5)
        ax.text(thr + 0.05, -0.85, "eşik", color=TEXT_2, fontsize=8)
        ax.set_title(f"{name}\nSpearman ρ = {tr(A[g]['spearman_distance_vs_cosine'], 3)}")
        ax.set_xlabel("Normalize uzayda Öklid mesafesi")
        ax.grid(False)
        tr_axis(ax, "x")
        tr_axis(ax, "y")
    axes[0].set_ylabel("SHAP kosinüs benzerliği")
    p = d["figures"] / "F1_rastgele_ciftler.png"
    finish_nolayout(fig, p, "A — Rastgele çiftler: mesafe ↔ açıklama benzerliği (spec §7.2)",
                    f"Grup başına 5.000 çift · çiftlerin yalnızca %{tr(100 * A['all']['share_within_threshold'], 1)}'i eşik içinde · " + cond,
                    SRC.format(slug=slug, f="step09_random_pairs.csv.gz"))
    out.append(p)

    # F2 — D katmanlı çiftler ve B en yakın komşu: mesafe ↔ benzerlik
    Dbins = [b for b in D["by_distance_bin"] if b["n"]]
    labels = [_bin_label(*b["rel_distance"]) for b in Dbins]
    Bmap = {_bin_label(*b["rel_distance"]): b for b in B["by_distance_bin"] if b["n"] >= 30}
    x = np.arange(len(Dbins))
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.plot(x, [100 * b["cosine"]["mean"] for b in Dbins], marker="o", ms=7, color=SERIES[0], label="D: kosinüs (ortalama)")
    ax.plot(x, [100 * b["top1_match"]["mean"] for b in Dbins], marker="s", ms=7, color=SERIES[1], label="D: top-1 isabet")
    bx = [i for i, l in enumerate(labels) if l in Bmap]
    ax.plot(bx, [100 * Bmap[labels[i]]["top1_match"]["mean"] for i in bx], marker="D", ms=7, color=SERIES[2],
            label="B: top-1 isabet (en yakın fit komşusu)")
    edge = labels.index(_bin_label(0.75, 1.0)) + 0.5
    ax.axvline(edge, color=NEUTRAL, lw=1.2, ls="--")
    ax.text(edge + 0.05, 92, "eşik (hit sınırı)", fontsize=8, color=TEXT_2)
    ax.axhline(100 * 0.2448, color=NEUTRAL, lw=1, ls=":")
    ax.text(len(x) - 0.6, 26, "top-1 şans düzeyi ~%24", fontsize=8, color=TEXT_2, ha="right")
    ax.set_xticks(x, labels)
    ax.set_xlabel("Çift mesafesi / eşik")
    ax.set_ylabel("Benzerlik (%)")
    ax.set_ylim(0, 100)
    tr_axis(ax)
    ax.legend(loc="upper right")
    p = d["figures"] / "F2_mesafe_benzerlik_katmanli.png"
    finish(fig, p, "D — Mesafe arttıkça açıklama benzerliği düzenli biçimde düşüyor",
           f"Mesafe aralığı başına ≤ {tr_int(D['per_bin_target'])} rastgele test çifti (katmanlı) · ρ(mesafe, kosinüs) = "
           f"{tr(D['spearman_distance_vs_cosine'], 3)} · " + cond, SRC.format(slug=slug, f="step09_hypothesis_report.json"))
    out.append(p)

    # F3 — B: en yakın komşu mesafesinin dağılımı ve doğruluk
    Bb = [b for b in B["by_distance_bin"] if b["n"]]
    bl = [_bin_label(*b["rel_distance"]) for b in Bb]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    xb = np.arange(len(Bb))
    axes[0].bar(xb, [100 * b["share"] for b in Bb], 0.6, color=SERIES[0], edgecolor="white")
    _bar_labels(axes[0], xb, [100 * b["share"] for b in Bb], lambda v: f"%{tr(v)}", dy=0.6)
    axes[0].set_xticks(xb, bl, rotation=0)
    axes[0].set_xlabel("En yakın komşu mesafesi / eşik")
    axes[0].set_ylabel("Sorguların payı (%)")
    axes[0].set_title(f"Sorguların %{tr(100 * B['share_nn_within_threshold'])}'sinin komşusu eşik içinde")
    tr_axis(axes[0])
    rel = nn.rel_distance
    edges = [0, 0.25, 0.5, 0.75, 1.0]
    mids, t1, cs, ns = [], [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (rel > lo) & (rel <= hi) if lo else (rel <= hi)
        mids.append(_bin_label(lo, hi)); t1.append(100 * nn.top1_match[m].mean()); cs.append(100 * nn.cosine[m].mean()); ns.append(int(m.sum()))
    xm = np.arange(len(mids))
    axes[1].plot(xm, t1, marker="o", ms=7, color=SERIES[1], label="top-1 isabet")
    axes[1].plot(xm, cs, marker="^", ms=7, color=SERIES[0], label="kosinüs (ortalama)")
    for i in range(len(xm)):
        axes[1].annotate(f"%{tr(t1[i])}\n(n={tr_int(ns[i])})", (xm[i], t1[i]), textcoords="offset points",
                         xytext=(0, -26), ha="center", fontsize=7.5, color=TEXT_2)
    axes[1].set_xticks(xm, mids)
    axes[1].set_xlim(-0.45, len(xm) - 0.55)
    axes[1].set_xlabel("En yakın komşu mesafesi / eşik (eşik içi)")
    axes[1].set_ylabel("Benzerlik (%)")
    axes[1].set_ylim(30, 85)
    axes[1].set_title("Komşu yakınlaştıkça doğruluk artıyor")
    tr_axis(axes[1])
    axes[1].legend(loc="upper right")
    p = d["figures"] / "F3_yerel_en_yakin_komsu.png"
    finish(fig, p, "B — Yerel analiz: her test sorgusu için kendi karar ağacındaki en yakın fit kaydı",
           f"{tr_int(B['n_queries'])} sorgu · eşik içinde top-1 %{tr(100 * B['within_threshold']['top1_match']['mean'])} · " + cond,
           SRC.format(slug=slug, f="step09_local_nn.csv"))
    out.append(p)

    # F4 — C: top-1 isabetsizliğinin teşhisi (iki neden)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    a = C["a_true_top1_in_index"]
    vals = [100 * a["top1_match_if_in_index"], 100 * a["top1_match_if_not_in_index"]]
    axes[0].bar([0, 1], vals, 0.55, color=[SERIES[0], SERIES[1]], edgecolor="white")
    _bar_labels(axes[0], [0, 1], vals, lambda v: f"%{tr(v)}")
    axes[0].set_xticks([0, 1], [f"KD-Tree sütunu\n(sorguların %{tr(100 * a['share'])}'i)",
                                f"KD-Tree'de yok\n(%{tr(100 * (1 - a['share']))}; ör. AMT_CREDIT)"])
    axes[0].set_ylabel("Top-1 isabet (%)")
    axes[0].set_title("(a) Gerçek ana neden KD-Tree'nin sütunu mu?")
    axes[0].set_ylim(0, 100)
    tr_axis(axes[0])
    bb = C["b_true_margin_bins"]
    xs = np.arange(len(bb))
    v2 = [100 * b["top1_match"] for b in bb]
    axes[1].bar(xs, v2, 0.6, color=[SEQ_BLUE[i] for i in (2, 3, 4, 5)], edgecolor="white")
    _bar_labels(axes[1], xs, v2, lambda v: f"%{tr(v)}")
    axes[1].set_xticks(xs, [f"{_bin_label(*b['ratio'])}\n(%{tr(100 * b['share'])})" for b in bb])
    axes[1].set_xlabel("Gerçek açıklamada |2. neden| / |1. neden| (sorgu payı)")
    axes[1].set_ylabel("Top-1 isabet (%)")
    axes[1].set_title("(b) İlk iki neden yakınsa top-1 kırılgan")
    axes[1].set_ylim(0, 100)
    tr_axis(axes[1])
    p = d["figures"] / "F4_top1_teshis.png"
    finish(fig, p, "C — Top-1 isabetsizliği nereden geliyor?",
           f"Eşik içindeki {tr_int(C['n'])} sorgu · asıl etken yakın-eşitlik (b); sütun eksikliği ikincil (a)",
           SRC.format(slug=slug, f="step09_hypothesis_report.json"))
    out.append(p)

    # F5 — gerçek ana nedenlerin dağılımı
    feats = list(C["top1_feature_distribution"].items())
    fig, ax = plt.subplots(figsize=(9, 4.6))
    y = np.arange(len(feats))[::-1]
    cols = [SERIES[0] if f["in_index"] else SERIES[1] for _, f in feats]
    ax.barh(y, [100 * f["share"] for _, f in feats], 0.62, color=cols, edgecolor="white")
    for yy, (_, f) in zip(y, feats):
        ax.text(100 * f["share"] + 0.4, yy, f"%{tr(100 * f['share'])}", va="center", fontsize=8.5)
    ax.set_yticks(y, [k for k, _ in feats])
    ax.set_xlabel("Gerçek top-1 nedenlerin payı (%)")
    ax.grid(axis="y", visible=False)
    ax.bar(0, 0, color=SERIES[0], label="KD-Tree'nin 10 sütunundan biri")
    ax.bar(0, 0, color=SERIES[1], label="KD-Tree'de yok")
    ax.legend(loc="lower right")
    tr_axis(ax, "x")
    p = d["figures"] / "F5_top1_neden_dagilimi.png"
    finish(fig, p, "Gerçek açıklamada en belirleyici neden hangi öznitelik?",
           "Top-1 nedenlerin %65'i EXT_SOURCE_3 ile EXT_SOURCE_2 arasında; AMT_CREDIT VIF ile elendiği için KD-Tree'de yok",
           SRC.format(slug=slug, f="step09_hypothesis_report.json"))
    out.append(p)

    # F6 — açıklama-marjı kapısı eğrisi (K12'nin doğduğu bulgu)
    G = C["c_margin_gating"]
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    xs = [100 * g["served_share"] for g in G]
    ys = [100 * g["critical_discrepancy_served"] for g in G]
    ax.plot(xs, ys, marker="o", ms=8, color=SERIES[0])
    for g, xx, yy in zip(G, xs, ys):
        ax.annotate(f"g = {tr(g['gate'], 1)}", (xx, yy), textcoords="offset points", xytext=(8, -12), fontsize=8.5,
                    color=TEXT)
    ax.set_xlabel("Ön açıklama sunulan sorgu payı (%)")
    ax.set_ylabel("Sunulanlarda kritik tutarsızlık (%)")
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 42)
    tr_axis(ax)
    tr_axis(ax, "x")
    p = d["figures"] / "F6_marj_kapisi_egrisi.png"
    finish(fig, p, "Açıklama-marjı kapısı: kapsam ↔ doğruluk ayarlanabilir hâle geliyor (K12)",
           "Önbellekteki açıklamanın |2.|/|1.| oranı ≤ g ise sunulur · ham fit komşularıyla (centroid'ler adım 11'de) · "
           "test kümesi (bu yüzden g adım 13'te val'de yeniden seçildi, K15)", SRC.format(slug=slug, f="step09_hypothesis_report.json"))
    out.append(p)

    # F7 — alt gruplar (sınıra yakınlık beklenen etken değil)
    W = [("Sınıra yakın", B["within_threshold_near_boundary"]), ("Sınırdan uzak", B["within_threshold_far_from_boundary"]),
         ("Onay ağacı", B["within_threshold_by_tree"]["accept"]), ("Red ağacı", B["within_threshold_by_tree"]["reject"])]
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    xs = np.arange(len(W))
    v = [100 * w["top1_match"]["mean"] for _, w in W]
    ax.bar(xs, v, 0.55, color=[SERIES[1], SERIES[0], SERIES[0], SERIES[0]], edgecolor="white")
    _bar_labels(ax, xs, v, lambda z: f"%{tr(z)}")
    ax.set_xticks(xs, [f"{n}\n(n={tr_int(w['n'])})" for n, w in W])
    ax.set_ylabel("Eşik içinde top-1 isabet (%)")
    ax.set_ylim(0, 85)
    tr_axis(ax)
    p = d["figures"] / "F7_alt_gruplar.png"
    finish(fig, p, "Ham komşularla karar sınırına yakınlık top-1'i yalnızca 1 puan düşürüyor",
           "Eşik içindeki en yakın fit komşusu · adım 13'te kısmen çürütüldü: centroid'lerle sınır etkisi ~10 puan (step13 F6)",
           SRC.format(slug=slug, f="step09_hypothesis_report.json"))
    out.append(p)

    # Tablolar
    rows = [[n, tr(A[g]["spearman_distance_vs_cosine"], 3), tr(A[g]["spearman_distance_vs_rmse"], 3),
             _pct(A[g]["share_within_threshold"], 2), _pct(A[g]["share_same_partition"]), _pct(A[g]["share_same_decision"]),
             f"{tr(A[g]['same_partition_and_decision']['spearman_distance_vs_cosine'], 3)} (n={A[g]['same_partition_and_decision']['n_pairs']})"]
            for g, n in titles.items()]
    out += table(rows, ["Grup", "ρ(mesafe,\nkosinüs)", "ρ(mesafe,\nRMSE)", "Eşik içi\nçift", "Aynı\nbölme", "Aynı\nkarar",
                        "Aynı bölme + karar:\nρ(mesafe, kosinüs)"], d, "T1_A_rastgele_ciftler",
                 "A — Rastgele çiftler (grup başına 5.000)", cond, col_widths=[1.9, 1.1, 1.1, 1.0, 0.9, 0.9, 1.9])
    wt = B["within_threshold"]
    out += table([["Eşik içinde komşusu olan sorgu", _pct(B["share_nn_within_threshold"])],
                  ["Eşik içinde top-1 / top-3", f"{_pct(wt['top1_match']['mean'])} / {_pct(wt['top3_overlap']['mean'])}"],
                  ["Eşik içinde kosinüs / Kendall τ / RMSE",
                   f"{tr(wt['cosine']['mean'], 3)} / {tr(wt['kendall_tau']['mean'], 3)} / {tr(wt['rmse']['mean'], 3)}"],
                  ["ρ(komşu mesafesi, kosinüs) / ρ(komşu mesafesi, top-1)",
                   f"{tr(B['spearman_nn_distance_vs_cosine'], 3)} / {tr(B['spearman_nn_distance_vs_top1'], 3)}"]]
                 + [[f"Eşik içinde: {n}", f"{_pct(w['top1_match']['mean'])} (n={tr_int(w['n'])})"] for n, w in W],
                 ["Ölçüm", "Değer"], d, "T2_B_yerel_komsu", "B — Yerel en yakın komşu (5.000 test sorgusu)", cond,
                 col_widths=[4.2, 2.6])
    out += table([[_bin_label(*b["rel_distance"]), b["n"], tr(b["cosine"]["mean"], 3), _pct(b["top1_match"]["mean"]),
                   _pct(b["same_decision"]["top1_match"]), _pct(b["share_same_decision"])] for b in Dbins],
                 ["Mesafe / eşik", "Çift", "Kosinüs", "Top-1", "Aynı kararda\ntop-1", "Aynı karar\npayı"], d,
                 "T3_D_katmanli_ciftler", "D — Mesafeye göre katmanlı çiftler",
                 f"ρ(mesafe, kosinüs) = {tr(D['spearman_distance_vs_cosine'], 3)}, ρ(mesafe, top-1) = {tr(D['spearman_distance_vs_top1'], 3)}; "
                 "her aralık eşit ağırlıklı", col_widths=[1.4, 0.8, 1.0, 0.9, 1.2, 1.1])
    out += table([[f"|2.|/|1.| {_bin_label(*b['ratio'])}", _pct(b["share"]), _pct(b["top1_match"])] for b in bb]
                 + [["Gerçek ana neden KD-Tree sütunu", _pct(a["share"]), _pct(a["top1_match_if_in_index"])],
                    ["Gerçek ana neden KD-Tree'de yok", _pct(1 - a["share"]), _pct(a["top1_match_if_not_in_index"])],
                    ["Top-1 yalnızca 10 KD-Tree sütunu içinde sorulsa", "—", _pct(C["top1_match_within_index_features"])]],
                 ["Alt grup", "Sorgu payı", "Top-1 isabet"], d, "T4_C_teshis", "C — Top-1 isabetsizliğinin teşhisi",
                 f"Eşik içindeki {tr_int(C['n'])} sorgu", col_widths=[3.6, 1.4, 1.4])
    out += table([["A", "Açıklama-marjı kapısı (yeni mekanizma)", "Kapsam ↔ tutarsızlık ayarlanabilir\n(ör. g=0,6: %38 / %16)", "Uygulandı (K12)"],
                  ["B", "AMT_CREDIT'i (ya da kredi/fiyat\noranını) KD-Tree'ye eklemek", "%11,9'luk sütun kaybının bir kısmı", "Adım 22 deney kolu"],
                  ["C", "Olduğu gibi devam etmek", "Bulgu raporlanır (K10)", "—"],
                  ["—", "Eşiği sıkılaştırmak", "Çok yakın komşuda bile top-1 %67", "Adım 22 taraması"],
                  ["—", "Sınıra yakınları muaf tutmak (spec)", "Etki küçük (%61,9 / %62,9)", "Adım 13'te yeniden ele\nalındı: adım 22 deney kolu"]],
                 ["", "Seçenek", "Beklenen etki", "Karar (kullanıcı)"], d, "T5_karar_noktasi",
                 "Adım 9 karar noktası: seçenekler ve karar", col_widths=[0.4, 3.0, 2.9, 2.0], align=["left"] * 4)
    _readme(d, "Adım 9 — Temel hipotez testi: rapor çıktıları",
            "Üretim: `python -m benchmark.hypothesis_test` (ölçüm + ham veri) ve `python -m benchmark.generate_reports step09`. "
            "Ayrıntılı anlatım: [step9_results.md](../../mdDosyalari/step9_results.md). Yeniden çalıştırmada A/B/C/D sonuçları "
            "eski raporla birebir aynı çıktı (sabit tohumlar).",
            [("F1_rastgele_ciftler.png", "Spec §7.2: rastgele çiftlerde mesafe ↔ kosinüs yoğunluğu, üç grup", "Yöntem / hipotez (zayıf global ilişki)"),
             ("F2_mesafe_benzerlik_katmanli.png", "D ve B: mesafe aralığına göre kosinüs ve top-1", "Ana bulgu: yakınlık benzerliği öngörüyor"),
             ("F3_yerel_en_yakin_komsu.png", "B: komşu mesafesi dağılımı ve eşik içi doğruluk", "Önbelleğin çalıştığı bölge"),
             ("F4_top1_teshis.png", "C: sütun kapsamı ve yakın-eşitlik", "Teşhis"),
             ("F5_top1_neden_dagilimi.png", "Gerçek ana nedenlerin dağılımı, KD-Tree'de olup olmadıkları", "Teşhis / AMT_CREDIT"),
             ("F6_marj_kapisi_egrisi.png", "Marj kapısı eğrisi (K12'nin kaynağı)", "Önerilen mekanizma"),
             ("F7_alt_gruplar.png", "Sınıra yakın/uzak, onay/red", "Spec'in güvenlik mekanizması tartışması")],
            [("T1_A_rastgele_ciftler", "A: korelasyonlar ve çiftlerin bölme/karar payları"), ("T2_B_yerel_komsu", "B: genel sonuçlar ve alt gruplar"),
             ("T3_D_katmanli_ciftler", "D: mesafe aralıklarına göre"), ("T4_C_teshis", "C: teşhis"), ("T5_karar_noktasi", "Karar noktası ve kararlar")],
            [("step09_random_pairs.csv.gz", "A: her rastgele çift (grup, mesafe, kosinüs)"),
             ("step09_local_nn.csv", "B: her sorgu (mesafe/eşik, kosinüs, top-1, sınır bandı)"),
             ("step09_hypothesis_report.json", "Bütün özetler ve koşullar")])
    return out


def finish_nolayout(fig, path, title, subtitle, source):
    """Renk çubuğu olan çok panelli grafikler için (tight_layout renk çubuğuyla çakışır)."""
    from benchmark.report_style import wrap
    w, h = fig.get_size_inches()
    fig.text(0.01, 1 - 0.08 / h, title, ha="left", va="top", fontsize=12.5, fontweight="bold", color=TEXT)
    fig.text(0.01, 1 - 0.40 / h, wrap(subtitle, w, 9), ha="left", va="top", fontsize=9, color=TEXT_2)
    fig.text(0.01, 0.06 / h, source, ha="left", va="bottom", fontsize=7.5, color=TEXT_2)
    fig.subplots_adjust(left=0.06, right=0.9, top=1 - 1.25 / h, bottom=0.85 / h, wspace=0.08)
    mappable = next((c for ax in fig.axes for c in ax.collections if hasattr(c, "get_array") and c.get_array() is not None), None)
    if mappable is not None:                                   # renk çubuğu panellerin DIŞINDA, ayrı eksende
        top, bottom = 1 - 1.25 / h, 0.85 / h
        cax = fig.add_axes([0.915, bottom, 0.012, top - bottom])
        cb = fig.colorbar(mappable, cax=cax)
        cb.set_label("çift sayısı (altıgen başına)", color=TEXT_2)
        cb.ax.yaxis.set_major_formatter(plt.matplotlib.ticker.FuncFormatter(lambda v, _: tr_int(int(round(v)))))
        cb.outline.set_visible(False)
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ============================================================================ ADIM 13
def step13() -> list:
    apply_style()
    slug = "step13_cevrimdisi_dogruluk"
    d = step_dirs(slug)
    J = lambda f: json.loads((d["data"] / f).read_text())  # noqa: E731
    E, V, SD, PL = (J("step13_offline_eval.json"), J("step13_gate_selection_val.json"),
                    J("step13_gate_single_vs_dual.json"), J("step13_offline_eval_centroid_pool.json"))
    with gzip.open(d["data"] / "step13_results_offline_test.csv.gz") as f:
        R = pd.read_csv(f)
    g = E["index"]["margin_gate"]
    cond = (f"Test kümesi ({tr_int(E['n_queries'])} başvuru; modele, indekse ve hiçbir seçime girmedi) · kapılar val'de seçildi: "
            f"onay {tr(g['accept'], 2)}, red {tr(g['reject'], 2)} · ölçek {tr(E['index']['clustering_threshold_scale'], 1)} · "
            f"model {E['model_version']}")
    src = SRC.format(slug=slug, f="step13_offline_eval.json")
    out = []

    # F1 — isteklerin dağılımı: sunulan / kapıdan geçmeyen / miss
    rows = [("Tümü", E["rates"]["hit_rate"], E["rates"]["served_rate"])] + [
        (n, E["by_tree"][k]["hit_rate"], E["by_tree"][k]["served_rate"]) for k, n in (("accept", "Onay ağacı"), ("reject", "Red ağacı"))]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    y = np.arange(len(rows))[::-1]
    for yy, (n, hit, srv) in zip(y, rows):
        segs = [srv, hit - srv, 1 - hit]
        left = 0
        for k, (sv, col) in enumerate(zip(segs, [SERIES[0], SERIES[1], SERIES[2]])):
            ax.barh(yy, 100 * sv, 0.55, left=left, color=col, edgecolor=SURFACE, lw=2,
                    label=["Ön açıklama sunuldu", "Hit ama marj kapısından geçmedi", "Miss (eşik içinde centroid yok)"][k]
                    if yy == y[0] else None)
            if sv > 0.04:
                ax.text(left + 100 * sv / 2, yy, _pct(sv), ha="center", va="center", fontsize=9, color="white", fontweight="bold")
            left += 100 * sv
        ax.text(101, yy, f"miss {_pct(1 - hit, 2)}", va="center", fontsize=8, color=TEXT_2)
    ax.set_yticks(y, [r[0] for r in rows])
    ax.set_xlim(0, 112)
    ax.set_xlabel("İsteklerin payı (%)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", ncol=3, bbox_to_anchor=(0, 1.0))
    tr_axis(ax, "x")
    p = d["figures"] / "F1_istek_dagilimi.png"
    finish(fig, p, "Başvuruların %45,5'ine ön açıklama anında sunuluyor; red grubunda %65", cond, src)
    out.append(p)

    # F2 — referanslarla karşılaştırma (top-1)
    refs = [("Şans düzeyi (Σ pᵢ²)", E["reference"]["chance_top1"]),
            ("Basit önbellek: ağaç başına tek açıklama", E["reference"]["naive_single_explanation_per_tree_top1"]),
            ("Fast-XAI, kapısız (tüm hit'ler)", E["hit_all"]["top1_match"]),
            ("Fast-XAI, kapılı (sunulanlar)", E["served"]["top1_match"]),
            ("Ham komşu üst sınırı (adım 9, g = 0,7)", 0.779)]
    fig, ax = plt.subplots(figsize=(9.5, 3.9))
    y = np.arange(len(refs))[::-1]
    ax.barh(y, [100 * v for _, v in refs], 0.6, color=[NEUTRAL, NEUTRAL, SERIES[0], SERIES[0], NEUTRAL], edgecolor="white")
    for yy, (_, v) in zip(y, refs):
        ax.text(100 * v + 0.8, yy, _pct(v), va="center", fontsize=9)
    ax.set_yticks(y, [n for n, _ in refs])
    ax.set_xlim(0, 90)
    ax.set_xlabel("Top-1 isabet (%)")
    ax.grid(axis="y", visible=False)
    tr_axis(ax, "x")
    p = d["figures"] / "F2_referanslar.png"
    finish(fig, p, "KD-Tree önbelleği basit alternatiflerden çok daha iyi", cond, src)
    out.append(p)

    # F3 — kapının etkisi: tüm hit / sunulan / geri çevrilen
    groups = [("Tüm hit'ler (kapı olmasaydı)", E["hit_all"]), ("Sunulan (kapıdan geçen)", E["served"]),
              ("Geri çevrilen", E["hit_not_served"])]
    metr = [("top1_match", "Top-1"), ("top3_overlap", "Top-3 örtüşme"), ("cosine", "Kosinüs"), ("kendall_tau", "Kendall τ")]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    w = 0.26
    xs = np.arange(len(metr))
    for k, (n, gg) in enumerate(groups):
        vals = [100 * gg[m] for m, _ in metr]
        ax.bar(xs + (k - 1) * (w + 0.01), vals, w, color=[SERIES[2], SERIES[0], SERIES[1]][k], edgecolor="white",
               label=f"{n} (n={tr_int(gg['n'])})")
        if k != 0 or True:
            for xx, v in zip(xs + (k - 1) * (w + 0.01), vals):
                ax.text(xx, v + 0.8, tr(v, 0), ha="center", fontsize=7.5, color=TEXT)
    ax.set_xticks(xs, [n for _, n in metr])
    ax.set_ylabel("Değer (%)")
    ax.set_ylim(0, 100)
    tr_axis(ax)
    ax.legend(loc="upper left", ncol=3, fontsize=8)
    p = d["figures"] / "F3_kapinin_etkisi.png"
    finish(fig, p, "Marj kapısı yanlış ana nedeni çoğunlukla geri çeviriyor",
           "Geri çevrilen ön açıklamaların yarıdan fazlası yanlış ana neden gösterecekti · " + cond, src)
    out.append(p)

    # F4 — ağaç başına kapı eğrileri: val (seçim) ve test
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), sharey=True)
    for ax, (k, name) in zip(axes, (("accept", "Onay ağacı"), ("reject", "Red ağacı"))):
        vc = pd.DataFrame(V["curves"][k]["points"])
        tc = pd.DataFrame(E["margin_gate_curves_test"][k]["points"])
        ax.plot(100 * vc.served_rate, 100 * vc.critical_discrepancy, color=SERIES[0], lw=2, label="val (seçim burada)")
        ax.plot(100 * tc.served_rate, 100 * tc.critical_discrepancy, color=SERIES[1], lw=1.6, marker="o", ms=4,
                label="test (yalnızca raporlama)")
        sel = V["selected"][k]
        ax.scatter([100 * sel["served_rate"]], [100 * sel["critical_discrepancy"]], s=90, color=SERIES[0], zorder=4,
                   edgecolor=SURFACE, lw=2)
        ax.annotate(f"seçilen g = {tr(sel['gate'], 2)}\nsunulan {_pct(sel['served_rate'])}",
                    (100 * sel["served_rate"], 100 * sel["critical_discrepancy"]), textcoords="offset points",
                    xytext=(-95, 18), fontsize=8.5)
        ax.axhline(25, color=NEUTRAL, lw=1, ls="--")
        ax.set_title(name)
        ax.set_xlabel("Ön açıklama sunulan sorgu payı (%)")
        ax.set_xlim(0, 100)
        tr_axis(ax, "x")
        tr_axis(ax)
    axes[0].set_ylabel("Sunulanlarda kritik tutarsızlık (%)")
    axes[0].legend(loc="upper left")
    axes[1].text(2, 25.6, "hedef %25", fontsize=8, color=TEXT_2)
    p = d["figures"] / "F4_kapi_egrileri.png"
    finish(fig, p, "Ağaç başına kapı: her ağaçta tutarsızlığı %25'i aşmayan en büyük g (K15)",
           "Seçim val üzerinde (0,01 ızgara); test eğrisi seçimde kullanılmadı · val ile test farkı < 0,5 puan",
           "Kaynak: data/step13_gate_selection_val.json, data/step13_offline_eval.json")
    out.append(p)

    # F5 — tek g ile ağaç başına g (test)
    var = [("single_overall", "Tek g (toplam hedef): 0,68"), ("single_strict", "Tek g (sıkı): 0,63"),
           ("dual", "Ağaç başına g: 0,63 / 0,75")]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    cats = [("Toplam", None), ("Onay", "accept"), ("Red", "reject")]
    xs = np.arange(len(cats))
    w = 0.26
    for k, (key, name) in enumerate(var):
        t = SD["variants"][key]["test"]
        srv = [100 * (t["served_rate"] if c is None else t[c]["served_rate"]) for _, c in cats]
        cd = [100 * (t["critical_discrepancy"] if c is None else t[c]["critical_discrepancy"]) for _, c in cats]
        col = [NEUTRAL, SERIES[1], SERIES[0]][k]
        for ax, vals in ((axes[0], srv), (axes[1], cd)):
            pos = xs + (k - 1) * (w + 0.01)
            ax.bar(pos, vals, w, color=col, edgecolor="white", label=name)
            for xx, v in zip(pos, vals):
                ax.text(xx, v + 0.6, tr(v), ha="center", fontsize=7.5, bbox=dict(fc=SURFACE, ec="none", pad=0.6))
    axes[1].axhline(25, color=NEUTRAL, lw=1, ls="--")
    axes[0].set_title("Ön açıklama sunulan (%)")
    axes[1].set_title("Sunulanlarda kritik tutarsızlık (%) — hedef %25")
    for ax in axes:
        ax.set_xticks(xs, [c for c, _ in cats])
        tr_axis(ax)
    axes[0].set_ylim(0, 80)
    axes[1].set_ylim(0, 34)
    axes[0].legend(loc="upper left", fontsize=8)
    p = d["figures"] / "F5_tek_ve_agac_basina_kapi.png"
    finish(fig, p, "Tek g toplam kapsamda iyi ama onay ağacında hedefi aşıyor; ağaç başına g her grupta tutuyor",
           "Üç varyant da val'de aynı kuralla seçildi, test kümesinde ölçüldü", "Kaynak: data/step13_gate_single_vs_dual.json")
    out.append(p)

    # F6 — karar sınırı ve mesafe
    hits = R[R.is_hit]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    nb = [("Sınıra yakın", True), ("Sınırdan uzak", False)]
    xs = np.arange(2)
    srv_t1 = [100 * R[(R.near_boundary == b) & R.is_served].top1_match.mean() for _, b in nb]
    all_t1 = [100 * hits[hits.near_boundary == b].top1_match.mean() for _, b in nb]
    axes[0].bar(xs - 0.18, all_t1, 0.34, color=SERIES[2], edgecolor="white", label="Kapısız (tüm hit'ler)")
    axes[0].bar(xs + 0.18, srv_t1, 0.34, color=SERIES[0], edgecolor="white", label="Kapılı (sunulanlar)")
    _bar_labels(axes[0], xs - 0.18, all_t1, lambda v: f"%{tr(v)}")
    _bar_labels(axes[0], xs + 0.18, srv_t1, lambda v: f"%{tr(v)}")
    axes[0].set_xticks(xs, [f"{n}\n(n={tr_int(int((R.near_boundary == b).sum()))})" for n, b in nb])
    axes[0].set_ylabel("Top-1 isabet (%)")
    axes[0].set_ylim(0, 95)
    axes[0].set_title("Karar sınırına yakınlık (log-odds bandı)")
    axes[0].legend(loc="upper left", fontsize=8)
    tr_axis(axes[0])
    sb = E["served_by_distance"]
    xs2 = np.arange(len(sb))
    v = [100 * b["top1_match"] for b in sb]
    axes[1].bar(xs2, v, 0.6, color=SERIES[0], edgecolor="white")
    _bar_labels(axes[1], xs2, v, lambda z: f"%{tr(z)}")
    axes[1].set_xticks(xs2, [f"{_bin_label(*b['rel_distance'])}\n(%{tr(100 * b['share_of_served'])})" for b in sb])
    axes[1].set_xlabel("Centroid mesafesi / eşik (parantez: sunulanların payı)")
    axes[1].set_ylabel("Sunulanlarda top-1 (%)")
    axes[1].set_ylim(0, 95)
    axes[1].set_title("Centroid'e mesafe")
    tr_axis(axes[1])
    p = d["figures"] / "F6_sinir_ve_mesafe.png"
    finish(fig, p, "Centroid'lerle karar sınırına yakınlık önemli hâle geliyor (adım 9'u kısmen çürüttü)", cond,
           SRC.format(slug=slug, f="step13_results_offline_test.csv.gz"))
    out.append(p)

    # F7 — marj ↔ doğruluk (kapının neden çalıştığı), satır düzeyinden
    fig, ax = plt.subplots(figsize=(10, 4.4))
    bins = np.arange(0.0, 1.0001, 0.05)
    for k, (kind, name) in enumerate((("accept", "Onay ağacı"), ("reject", "Red ağacı"))):
        h = hits[hits.tree_kind == kind]
        c = pd.cut(h.centroid_margin, bins, include_lowest=True)
        gr = h.groupby(c, observed=True).top1_match.agg(["mean", "size"])
        gr = gr[gr["size"] >= 50]
        mids = [iv.mid for iv in gr.index]
        ax.plot(mids, 100 * gr["mean"], marker="o", ms=5, color=SERIES[k], label=f"{name} (kutu başına ≥ 50 hit)")
        gv = g[kind]
        ax.axvline(gv, color=SERIES[k], lw=1, ls="--")
        ax.text(gv - 0.01, 22 + 6 * k, f"kapı {tr(gv, 2)}", color=TEXT_2, fontsize=8, ha="right")
    ax.set_xlabel("Centroid açıklamasının marjı |2. neden| / |1. neden| (kurulumda bilinir)")
    ax.set_ylabel("Hit'lerde top-1 isabet (%)")
    ax.set_xlim(0, 1)
    ax.set_ylim(20, 100)
    tr_axis(ax)
    tr_axis(ax, "x")
    ax.legend(loc="upper right")
    p = d["figures"] / "F7_marj_dogruluk.png"
    finish(fig, p, "Önbellekteki açıklamanın marjı doğruluğu önceden söylüyor: kapı bu yüzden çalışıyor",
           "Her test hit'i, centroid marjına göre 0,05'lik kutulara ayrıldı · kesik çizgiler seçilen kapılar · " + cond,
           SRC.format(slug=slug, f="step13_results_offline_test.csv.gz"))
    out.append(p)

    # F8 — üç bağımsız küme: val / test / centroid_pool
    sets = [("val (seçim)", {"Toplam": V["selected"]["overall"], "Onay": V["selected"]["accept"], "Red": V["selected"]["reject"]}),
            ("test", {"Toplam": {"served_rate": E["rates"]["served_rate"], "critical_discrepancy": E["served"]["critical_discrepancy_rate"]},
                      "Onay": {"served_rate": E["by_tree"]["accept"]["served_rate"], "critical_discrepancy": E["by_tree"]["accept"]["served"]["critical_discrepancy_rate"]},
                      "Red": {"served_rate": E["by_tree"]["reject"]["served_rate"], "critical_discrepancy": E["by_tree"]["reject"]["served"]["critical_discrepancy_rate"]}}),
            ("centroid_pool (ek tekrar)", {"Toplam": {"served_rate": PL["rates"]["served_rate"], "critical_discrepancy": PL["served"]["critical_discrepancy_rate"]},
                                           "Onay": {"served_rate": PL["by_tree"]["accept"]["served_rate"], "critical_discrepancy": PL["by_tree"]["accept"]["served"]["critical_discrepancy_rate"]},
                                           "Red": {"served_rate": PL["by_tree"]["reject"]["served_rate"], "critical_discrepancy": PL["by_tree"]["reject"]["served"]["critical_discrepancy_rate"]}})]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    cats = ["Toplam", "Onay", "Red"]
    xs = np.arange(3)
    for k, (name, dd) in enumerate(sets):
        pos = xs + (k - 1) * 0.27
        for ax, key in ((axes[0], "served_rate"), (axes[1], "critical_discrepancy")):
            vals = [100 * dd[c][key] for c in cats]
            ax.bar(pos, vals, 0.26, color=SERIES[k], edgecolor="white", label=name)
            for xx, v in zip(pos, vals):
                ax.text(xx, v + 0.6, tr(v), ha="center", fontsize=7.5, bbox=dict(fc=SURFACE, ec="none", pad=0.6))
    axes[1].axhline(25, color=NEUTRAL, lw=1, ls="--")
    axes[0].set_title("Ön açıklama sunulan (%)")
    axes[1].set_title("Sunulanlarda kritik tutarsızlık (%)")
    for ax in axes:
        ax.set_xticks(xs, cats)
        tr_axis(ax)
    axes[0].set_ylim(0, 80)
    axes[1].set_ylim(0, 34)
    axes[0].legend(loc="upper left", fontsize=8)
    p = d["figures"] / "F8_uc_bagimsiz_kume.png"
    finish(fig, p, "Sonuçlar üç bağımsız kümede ~1 puan içinde tekrarlanıyor",
           "Parametreler yalnızca val'de seçildi; centroid_pool hiçbir seçimde ve indekste kullanılmadı (tek seferlik sorgu, K5)",
           "Kaynak: data/step13_gate_selection_val.json, step13_offline_eval.json, step13_offline_eval_centroid_pool.json")
    out.append(p)

    # Tablolar
    rr = E["rates"]
    out += table([["Hit (eşik içinde centroid)", _pct(rr["hit_rate"], 2)], ["Ön açıklama sunuldu", _pct(rr["served_rate"], 2)],
                  ["Hit ama kapıdan geçmedi → pending + acil kuyruk", _pct(rr["hit_but_gated_rate"], 2)],
                  ["Miss → pending + acil kuyruk", _pct(rr["miss_rate"], 2)],
                  ["Yönlendirici tekil sorgu p50 / p95 / p99",
                   f"{tr(E['router_single_query_ms']['p50'], 3)} / {tr(E['router_single_query_ms']['p95'], 3)} / {tr(E['router_single_query_ms']['p99'], 3)} ms"]],
                 ["Oran", "Değer"], d, "T1_temel_oranlar", "Temel oranlar (test)", cond, col_widths=[4.4, 2.4])
    mm = [("top1_match", "Top-1 isabet"), ("critical_discrepancy_rate", "Kritik tutarsızlık"), ("discrepancy_rate", "Herhangi bir ilk-3 sıra değişimi"),
          ("top3_overlap", "Top-3 örtüşme"), ("kendall_tau", "Kendall τ"), ("cosine", "Kosinüs"), ("rmse", "RMSE (log-odds)")]
    fmt = lambda m, v: tr(v, 3) if m in ("kendall_tau", "cosine", "rmse") else _pct(v)  # noqa: E731
    out += table([[n] + [fmt(m, gg[m]) for _, gg in groups] for m, n in mm],
                 ["Metrik", "Tüm hit'ler", "Sunulan", "Geri çevrilen"], d, "T2_dogruluk_metrikleri",
                 "Açıklama doğruluğu: kapının etkisi", cond, col_widths=[3.0, 1.4, 1.4, 1.5], highlight_rows=[1])
    out += table([[n, tr_int(E["by_tree"][k]["n_queries"]), _pct(E["by_tree"][k]["hit_rate"], 2), _pct(E["by_tree"][k]["served_rate"]),
                   _pct(E["by_tree"][k]["served"]["top1_match"]), _pct(E["by_tree"][k]["served"]["critical_discrepancy_rate"]),
                   _pct(V["selected"][k]["critical_discrepancy"])] for k, n in (("accept", "Onay ağacı"), ("reject", "Red ağacı"))],
                 ["Ağaç", "Sorgu", "Hit", "Sunulan", "Top-1", "Kritik\ntutarsızlık", "val'deki\ntutarsızlık"], d, "T3_agac_bazinda",
                 "Ağaç bazında (kapılar val'de: onay 0,63, red 0,75)", cond, col_widths=[1.5, 1.0, 1.0, 1.0, 1.0, 1.2, 1.2])
    out += table([[name] + [f"{_pct(SD['variants'][key]['test'][c]['served_rate'])} / {_pct(SD['variants'][key]['test'][c]['critical_discrepancy'])}"
                            if c else f"{_pct(SD['variants'][key]['test']['served_rate'])} / {_pct(SD['variants'][key]['test']['critical_discrepancy'])}"
                            for c in (None, "accept", "reject")] for key, name in var],
                 ["Varyant", "Toplam: sunulan / tutarsızlık", "Onay", "Red"], d, "T4_tek_ve_agac_basina_kapi",
                 "Tek g ile ağaç başına g (test)", "Hepsi val'de aynı kuralla seçildi (0,01 ızgara, hedef %25)",
                 col_widths=[2.6, 2.4, 1.8, 1.8], highlight_rows=[2])
    out += table([[name] + [f"{_pct(dd[c]['served_rate'])} / {_pct(dd[c]['critical_discrepancy'])}" for c in cats] for name, dd in sets],
                 ["Küme", "Toplam: sunulan / tutarsızlık", "Onay", "Red"], d, "T5_uc_bagimsiz_kume",
                 "Üç bağımsız küme: val (seçim), test, centroid_pool (ek tekrar)", None, col_widths=[2.6, 2.4, 1.8, 1.8])
    out += table([[n, _pct(v)] for n, v in refs], ["Sistem", "Top-1"], d, "T6_referanslar", "Referanslarla karşılaştırma (top-1)",
                 "Ham komşu üst sınırı adım 9'dan (test, g = 0,7, ham fit kayıtları)", col_widths=[4.4, 1.4], highlight_rows=[3])
    _readme(d, "Adım 13 — Çevrimdışı doğruluk ölçümü (test kümesi): rapor çıktıları",
            "Üretim: `python -m benchmark.offline_eval` ve `python -m benchmark.gate_selection` (ölçüm), "
            "`python -m benchmark.export_results step13` (veriyi results/'a aktarır), "
            "`python -m benchmark.generate_reports step13`. Ayrıntı: ILERLEME.md → Adım 13, K15, Ara Değerlendirme.",
            [("F1_istek_dagilimi.png", "Sunulan / kapıdan geçmeyen / miss, ağaç başına", "Ana sonuç (kapsam)"),
             ("F2_referanslar.png", "Şans, basit önbellek, kapısız, kapılı, ham komşu üst sınırı", "Ana sonuç (doğruluk)"),
             ("F3_kapinin_etkisi.png", "Tüm hit / sunulan / geri çevrilen: dört metrik", "Mekanizma"),
             ("F4_kapi_egrileri.png", "Ağaç başına kapı eğrileri: val ve test, seçilen noktalar", "Yöntem (K15)"),
             ("F5_tek_ve_agac_basina_kapi.png", "Üç kapı varyantının test sonuçları", "Tasarım kararı"),
             ("F6_sinir_ve_mesafe.png", "Karar sınırı ve centroid mesafesine göre top-1", "Tartışma"),
             ("F7_marj_dogruluk.png", "Centroid marjı ↔ top-1 (satır düzeyi)", "Kapının neden çalıştığı"),
             ("F8_uc_bagimsiz_kume.png", "val / test / centroid_pool tekrarlanabilirlik", "Geçerlilik / sınırlılık")],
            [("T1_temel_oranlar", "Hit, sunulan, kapı, miss, yönlendirici süresi"), ("T2_dogruluk_metrikleri", "Yedi metrik, üç grup"),
             ("T3_agac_bazinda", "Ağaç başına sonuçlar"), ("T4_tek_ve_agac_basina_kapi", "Kapı varyantları"),
             ("T5_uc_bagimsiz_kume", "Üç küme"), ("T6_referanslar", "Referanslar")],
            [("step13_results_offline_test.csv.gz", "Her test başvurusu: karar, ağaç, hit/served, centroid, mesafe, marjlar, metrikler"),
             ("step13_offline_eval.json", "Test özeti ve kırılımlar"), ("step13_offline_eval_centroid_pool.json", "centroid_pool tekrarı"),
             ("step13_gate_selection_val.json", "val kapı eğrileri ve seçim"), ("step13_gate_single_vs_dual.json", "Kapı varyantları"),
             ("provenance.json", "Dosyaların kaynağı ve aktarım zamanı")])
    return out


# ============================================================================ ADIM 15
def _flow15(path, cond):
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, t, b, c):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#ffffff", ec=c, lw=1.6))
        ax.text(x + 0.12, y + h - 0.2, t, fontsize=9.3, fontweight="bold", color=TEXT, va="top")
        ax.text(x + 0.12, y + h - 0.52 - 0.22 * t.count("\n"), b, fontsize=8.1, color=TEXT_2, va="top", linespacing=1.3)

    def arr(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.2, color=TEXT_2))

    ax.text(0.1, 5.0, "Adım 14 — senkron", fontsize=10, fontweight="bold", color=SERIES[1])
    box(0.1, 3.35, 2.6, 1.45, "İstek", "önişleme → karar →\nKD-Tree + kapı", SERIES[1])
    box(3.1, 3.35, 3.4, 1.45, "Sunulamıyorsa: TreeSHAP\n(aynı istekte)", "kullanıcı ~2 ms bekler;\nyük altında kuyruk süresi kadar", SERIES[1])
    box(6.9, 3.35, 2.4, 1.45, "Yanıt: final", "ilk yanıt = açıklama", SERIES[1])
    arr(2.7, 4.07, 3.1, 4.07)
    arr(6.5, 4.07, 6.9, 4.07)
    ax.text(0.1, 2.75, "Adım 15 — asenkron", fontsize=10, fontweight="bold", color=SERIES[0])
    box(0.1, 0.85, 2.6, 1.7, "İstek", "önişleme → karar →\nKD-Tree + kapı\n(sunulamıyor)", SERIES[0])
    box(3.1, 0.85, 2.5, 1.7, "Broker Redis", "sonuç kaydı (HSET+EXPIRE)\n+ mesaj (LPUSH,\nshap.urgent)", NEUTRAL)
    box(3.1, 0.05, 2.5, 0.65, "Yanıt: pending (~1 ms)", "", SERIES[0])
    box(6.0, 0.85, 2.3, 1.7, "Acil worker (solo)", "gerçek TreeSHAP\n→ kayda 'final'\n→ dedup (cache Redis)", SERIES[0])
    box(8.7, 0.85, 2.2, 1.7, "GET /explanation", "stage: final\nkendi top_reasons'ı", SERIES[0])
    arr(2.7, 1.7, 3.1, 1.7)
    arr(1.4, 0.85, 3.1, 0.37)
    arr(5.6, 1.7, 6.0, 1.7)
    arr(8.3, 1.7, 8.7, 1.7)
    finish(fig, path, "Senkron (adım 14) ve asenkron (adım 15) akış",
           "Asenkron yapıda sunulamayan istek TreeSHAP'ı beklemez; karar ve 'pending' hemen döner",
           "Kod: app/api/service.py, app/tasks/{celery_app,celery_tasks,result_store}.py · " + cond)


def step15() -> list:
    apply_style()
    slug = "step15_asenkron_mimari"
    d = step_dirs(slug)
    J = lambda f: json.loads((d["data"] / f).read_text())  # noqa: E731
    A4, A1, LB, WU, WP = (J("step15_async_report_4w.json"), J("step15_async_report_1w.json"), J("step15_latency_breakdown.json"),
                          J("step15_warm_up.json"), J("step15_worker_pools.json"))
    cond = "Servis düzeyi (HTTP hariç) · tek istemci · istemci, API, iki Redis ve worker'lar aynı makinede · Apple M1 (4P+4E), 8 GB"
    S = {s["label"]: s for s in LB["scenarios"]}
    out = []
    p = d["figures"] / "F1_akis_semasi.png"
    _flow15(p, "Apple M1, 8 GB")
    out.append(p)

    # F2 — adil karşılaştırma: ilk yanıt (rekabetsiz, arka arkaya)
    sync = A4["sync_same_burst"]["responses_ms"]
    a_pend = S["worker kapalı · arka arkaya"]["components_ms"]["wall_ms"]["p50"]
    a_prel = S["worker kapalı · ön açıklama yolu (karşılaştırma)"]["components_ms"]["wall_ms"]["p50"]
    sr = 0.4547
    cats = ["Ön açıklama sunulan\n(%45,5)", "Sunulamayan\n(%54,5)", "Karışık iş yükü\n(ağırlıklı ortalama)"]
    sv = [sync["preliminary"]["p50"], sync["final"]["p50"], sr * sync["preliminary"]["p50"] + (1 - sr) * sync["final"]["p50"]]
    av = [a_prel, a_pend, sr * a_prel + (1 - sr) * a_pend]
    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    xs = np.arange(3)
    ax.bar(xs - 0.19, sv, 0.36, color=SERIES[1], edgecolor="white", label="Senkron (adım 14): sunulamayan TreeSHAP'ı bekler")
    ax.bar(xs + 0.19, av, 0.36, color=SERIES[0], edgecolor="white", label="Asenkron (adım 15): sunulamayan 'pending' alır")
    _bar_labels(ax, xs - 0.19, sv, lambda v: f"{tr(v, 2)} ms", dy=0.04)
    _bar_labels(ax, xs + 0.19, av, lambda v: f"{tr(v, 2)} ms", dy=0.04)
    ax.text(xs[1] + 0.19, av[1] + 0.32, f"−%{tr(100 * (1 - av[1] / sv[1]), 0)}", ha="center", fontsize=9, fontweight="bold", color=SERIES[0])
    ax.text(xs[2] + 0.19, av[2] + 0.32, f"−%{tr(100 * (1 - av[2] / sv[2]), 0)}", ha="center", fontsize=9, fontweight="bold", color=SERIES[0])
    ax.set_xticks(xs, cats)
    ax.set_ylabel("İlk yanıt süresi, p50 (ms)")
    ax.set_ylim(0, 3.0)
    tr_axis(ax)
    ax.legend(loc="upper left", fontsize=8.5)
    p = d["figures"] / "F2_ilk_yanit_sync_async.png"
    finish(fig, p, "İlk yanıt: sunulamayan istekte %57, karışık iş yükünde %45 kısalıyor",
           "Aynı koşullar: worker'lar boşta, istekler arka arkaya (step15_results.md §9) · " + cond,
           "Kaynak: data/step15_latency_breakdown.json, data/step15_async_report_4w.json (sync)")
    out.append(p)

    # F3 — kuyruk birikimi: ilk yanıt sabit, sonuç gecikir (log ölçek)
    conds = [("Yüksüz · 4 worker", A4["paced"]), ("Patlama · 4 worker", A4["burst"]), ("Yüksüz · 1 worker", A1["paced"]),
             ("Patlama · 1 worker\n(kuyruk ~490)", A1["burst"])]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    xs = np.arange(4)
    for ax, key, title in ((axes[0], "first", "Kullanıcının ilk yanıtı ('pending')"), (axes[1], "comp", "Gerçek açıklamanın gelmesi")):
        for k, q in enumerate(("p50", "p99")):
            vals = [(c["responses_ms"]["pending"][q] if key == "first" else c["completion_ms"][q]) for _, c in conds]
            pos = xs + (k - 0.5) * 0.36
            ax.bar(pos, vals, 0.34, color=[SERIES[0], SERIES[1]][k], edgecolor="white", label=q)
            for xx, v in zip(pos, vals):
                ax.text(xx, v * 1.12, tr(v, 1) if v < 100 else tr_int(int(round(v))), ha="center", fontsize=7.5)
        ax.set_yscale("log")
        ax.set_ylim(0.3, 6000)
        ax.set_xticks(xs, [n for n, _ in conds], fontsize=8.5)
        ax.set_title(title)
        ax.set_ylabel("ms (log ölçek)")
        ax.yaxis.set_major_formatter(plt.matplotlib.ticker.FuncFormatter(lambda v, _: tr_int(int(round(v))) if v >= 1 else tr(v, 1)))
        ax.legend(loc="upper left")
    p = d["figures"] / "F3_kuyruk_birikimi.png"
    finish(fig, p, "Kuyruk birikince sonuç gecikiyor ama kullanıcının ilk yanıtı değişmiyor",
           "1 worker (~295 görev/sn) saniyede ~496 bekleyen istekle karşılaşınca kuyruk ~490 göreve birikti · " + cond,
           "Kaynak: data/step15_async_report_4w.json, data/step15_async_report_1w.json")
    out.append(p)

    # F4 — bileşen dökümü (yığılmış, medyanlar)
    keys = ["worker kapalı · arka arkaya", "worker kapalı · 5 ms aralıklı, meşgul bekleme", "worker kapalı · 5 ms aralıklı",
            "4 worker açık · 5 ms aralıklı", "4 worker açık · arka arkaya"]
    names = ["Worker kapalı · arka arkaya", "Worker kapalı · 5 ms aralık (meşgul bekleme)", "Worker kapalı · 5 ms aralık (sleep)",
             "4 worker · 5 ms aralık (sleep)", "4 worker · arka arkaya (ilk denemenin koşulu)"]
    parts = [("Önişleme + karar + KD-Tree", lambda c: c["svc_preprocess"]["p50"] + c["svc_predict"]["p50"] + c["svc_cache"]["p50"]),
             ("Kayıt (1 Redis gidiş-dönüşü)", lambda c: c["store_put_ms"]["p50"]),
             ("Kuyruğa atma: Redis", lambda c: c["send_task_redis_ms"]["p50"]),
             ("Kuyruğa atma: Celery Python", lambda c: c["send_task_python_ms"]["p50"])]
    cols = [SERIES[0], SERIES[1], SERIES[2], EXTRA[0], EXTRA[1]]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    y = np.arange(len(keys))[::-1]
    for yy, k in zip(y, keys):
        c = S[k]["components_ms"]
        left = 0
        segs = [f(c) for _, f in parts]
        segs.append(max(c["wall_ms"]["p50"] - sum(segs), 0))
        for j, sv_ in enumerate(segs):
            ax.barh(yy, sv_, 0.6, left=left, color=cols[j], edgecolor=SURFACE, lw=2,
                    label=(([n for n, _ in parts] + ["Diğer (yanıt hazırlama, ölçüm)"])[j]) if yy == y[0] else None)
            left += sv_
        ax.text(c["wall_ms"]["p50"] + 0.05, yy, f"toplam p50 {tr(c['wall_ms']['p50'], 2)} ms · p99 {tr(c['wall_ms']['p99'], 1)}",
                va="center", fontsize=8.5)
    ax.set_yticks(y, names)
    ax.set_xlim(0, 4.6)
    ax.set_xlabel("Sunulamayan isteğin ilk yanıtı: bileşenlerin medyanları (ms)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", ncol=3, bbox_to_anchor=(-0.32, 1.0), fontsize=8)
    tr_axis(ax, "x")
    p = d["figures"] / "F4_bilesen_dokumu.png"
    finish(fig, p, "'1,5–5,7 ms' bir hata değil: yoğunluk ve işlemcinin boşta uyuması",
           "300 sunulamayan test başvurusu her koşulda · bileşen medyanlarının toplamı toplamın medyanına yaklaşık eşit · " + cond,
           "Kaynak: data/step15_latency_breakdown.json")
    out.append(p)

    # F5 — işlemcinin boşta uyuması: ayırt edici deney
    pc = LB["pure_cpu_control"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    labs = ["Arka arkaya", "5 ms sleep", "5 ms meşgul\nbekleme"]
    v1 = [pc["arka arkaya"]["p50"], pc["5 ms sleep"]["p50"], pc["5 ms meşgul bekleme"]["p50"]]
    v2 = [S["worker kapalı · arka arkaya"]["components_ms"]["wall_ms"]["p50"], S["worker kapalı · 5 ms aralıklı"]["components_ms"]["wall_ms"]["p50"],
          S["worker kapalı · 5 ms aralıklı, meşgul bekleme"]["components_ms"]["wall_ms"]["p50"]]
    for ax, v, t, yl in ((axes[0], v1, "Saf XGBoost kararı (Redis yok, kodumuz yok)", "Süre p50 (ms)"),
                         (axes[1], v2, "Sunulamayan isteğin ilk yanıtı (worker'lar kapalı)", "Süre p50 (ms)")):
        ax.bar([0, 1, 2], v, 0.55, color=[SERIES[0], SERIES[1], SERIES[0]], edgecolor="white")
        _bar_labels(ax, [0, 1, 2], v, lambda z: f"{tr(z, 3)} ms", dy=max(v) * 0.02)
        ax.set_xticks([0, 1, 2], labs)
        ax.set_title(t)
        ax.set_ylabel(yl)
        ax.set_ylim(0, max(v) * 1.25)
        tr_axis(ax)
    p = d["figures"] / "F5_islemci_bosta_uyuma.png"
    finish(fig, p, "İstekler seyrekleşince süre uzuyor; işlemci çalışır tutulunca uzamıyor",
           "Aynı 5 ms boşluk: sleep ile çekirdek boşa düşer, meşgul beklemeyle düşmez · neden: M1 güç yönetimi · Apple M1 (4P+4E)",
           "Kaynak: data/step15_latency_breakdown.json")
    out.append(p)

    # F6 — worker havuzu karşılaştırması
    pools = WP["pools"]
    fig, ax = plt.subplots(figsize=(10, 3.9))
    y = np.arange(len(pools))[::-1]
    vals = [pl["throughput_per_s"] for pl in pools]
    cols = [SERIES[0] if "seçilen" in pl["label"] else NEUTRAL for pl in pools]
    ax.barh(y, vals, 0.6, color=cols, edgecolor="white")
    for yy, pl in zip(y, pools):
        txt = (f"{tr(pl['throughput_per_s'], 1)} görev/sn" if pl["completed"] else
               f"çalışmıyor: {pl['task_errors']}/{pl['n_tasks']} görev hata verdi (macOS, celery#9894)")
        if pl["timed_out"] and pl["completed"]:
            txt += f" ({pl['completed']}/{pl['n_tasks']} görev {tr(WP['conditions']['timeout_seconds'], 0)} sn'de)"
        ax.text(pl["throughput_per_s"] + 10, yy, txt, va="center", fontsize=8.5)
    ax.set_yticks(y, [pl["label"] for pl in pools])
    ax.set_xlim(0, 1250)
    ax.set_xlabel("Kuyruğu boşaltma hızı (görev/sn, gerçek TreeSHAP)")
    ax.grid(axis="y", visible=False)
    tr_axis(ax, "x")
    p = d["figures"] / "F6_worker_havuzlari.png"
    finish(fig, p, "macOS'ta worker havuzu seçimi: N ayrı solo süreç (K18)",
           "Her yapılandırmada gerçek test başvuruları acil kuyruğa atıldı; boşalma süresi gönderim dahil · Apple M1, 8 GB",
           "Kaynak: data/step15_worker_pools.json (benchmark/worker_pool_check.py)")
    out.append(p)

    # F7 — bağlantı ısıtma
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for k, (key, name) in enumerate((("off", "Isıtma kapalı"), ("on", "Isıtma açık (adım 15 eki)"))):
        runs = np.array([[r["wall_ms"] for r in run["first_requests"]] for run in WU[key]])
        m = runs.mean(axis=0)
        xs = np.arange(1, runs.shape[1] + 1)
        ax.plot(xs, m, marker="o", ms=8, color=[SERIES[1], SERIES[0]][k], label=f"{name} (3 tekrar ortalaması)")
        for xx, v in zip(xs, m):
            ax.annotate(f"{tr(v, 1)}", (xx, v), textcoords="offset points", xytext=(0, 9 if k == 1 else -15),
                        ha="center", fontsize=8, color=[SERIES[1], SERIES[0]][k])
    ax.set_yscale("log")
    ax.set_ylim(0.6, 40)
    ax.set_xticks(range(1, 6))
    ax.set_xlabel("Servis açıldıktan sonraki istek sırası")
    ax.set_ylabel("Sunulamayan isteğin ilk yanıtı (ms, log)")
    ax.yaxis.set_major_formatter(plt.matplotlib.ticker.FuncFormatter(lambda v, _: tr_int(int(round(v))) if v >= 1 else tr(v, 1)))
    ax.legend(loc="upper right")
    p = d["figures"] / "F7_baglanti_isitma.png"
    finish(fig, p, "Bağlantı ısıtma ilk isteği ~19 ms'den ~3,5 ms'ye indiriyor",
           "Her koşul yeni bir süreçte, 3 tekrar · ısıtma açılışa bir kez ~14 ms ekliyor · 2.–4. isteklerde ısıtmalı "
           "koşum biraz yavaş (1,6–1,9 / 1,1–1,6 ms); 3 tekrarla gürültüden ayırt edilemiyor · Apple M1, 8 GB",
           "Kaynak: data/step15_warm_up.json")
    out.append(p)

    # F8 — yük altında beklenen kazanç: kuyruk modeli (ÖLÇÜM DEĞİL)
    share = 1 - sr
    rho = np.linspace(0.05, 1.82, 500)
    base = np.where(rho < 0.995, rho / (1 - np.minimum(rho, 0.995)), np.nan)
    fx = rho * share
    fast = np.where(fx < 0.995, fx / (1 - np.minimum(fx, 0.995)), np.nan)
    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    ax.plot(rho, base, color=SERIES[1], label="Önbelleksiz asenkron (S2): her istek kuyruğa")
    ax.plot(rho, fast, color=SERIES[0], label=f"Fast-XAI (S3): yalnızca sunulamayan %{tr(100 * share, 1)} kuyruğa")
    ax.axvline(1.0, color=NEUTRAL, lw=1, ls="--")
    ax.text(1.02, 30, "S2'nin kapasitesi\n(kuyruk sınırsız büyür)", fontsize=8, color=TEXT_2)
    ax.axvline(1 / share, color=NEUTRAL, lw=1, ls=":")
    ax.text(1 / share + 0.015, 30, f"S3'ün\nkapasitesi\n(~{tr(1 / share, 2)}×)", fontsize=8, color=TEXT_2)
    ax.set_yscale("log")
    ax.set_ylim(0.04, 100)
    ax.set_xlim(0, 1.95)
    ax.set_xlabel("Gelen istek yükü / acil hat kapasitesi (S2'ye göre)")
    ax.set_ylabel("Ortalama kuyrukta bekleme\n(TreeSHAP süresi cinsinden, log)")
    ax.yaxis.set_major_formatter(plt.matplotlib.ticker.FuncFormatter(lambda v, _: tr(v, 2).rstrip("0").rstrip(",")))
    tr_axis(ax, "x")
    ax.legend(loc="lower right", fontsize=8.5)
    p = d["figures"] / "F8_yuk_altinda_beklenti.png"
    finish(fig, p, "Yük altında açıklama süresinde farkın açılması bekleniyor — KUYRUK MODELİ, ÖLÇÜM DEĞİL",
           "M/M/1 sezgisi: bekleme ∝ ρ/(1−ρ) · gerçek ölçüm adım 22–23'te üç sistemle (K19) · step15_results.md §14",
           "Model girdisi: test kümesinde sunulma oranı %45,47 (adım 13); doğrulama yükü (adım 16–17) dahil değil")
    out.append(p)

    # Tablolar
    out += table([["Docker'a ne zaman?", "Sonra (adım 21); şimdilik yerel", "Önce yerelde çalıştırıp kontrol"],
                  ["Sonuç deposu nerede?", "Broker Redis + TTL", "LRU kaydı sessizce silerdi; noeviction\nhata verir"],
                  ["Dedup şimdi mi?", "Şimdi, kapatılabilir", "Cache Redis'in tek görevi"],
                  ["Senkron yol?", "Config seçeneği (explain_mode)", "Referans ölçüm, Redis'siz çalışma"],
                  ["TTL?", "48 saat", "Doğrulama süre sınırı 24 sa + pay"],
                  ["Worker havuzu?", "N ayrı solo süreç", "macOS'ta prefork çalışmıyor; Docker'daki\n--scale modeliyle aynı"]],
                 ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T1_kararlar", "Adım 15 kararları (ILERLEME.md → K18)",
                 col_widths=[2.0, 2.6, 3.4], align=["left"] * 3)
    out += table([[n, f"{tr(c['responses_ms']['pending']['p50'], 2)} / {tr(c['responses_ms']['pending']['p99'], 2)}",
                   f"{tr(c['completion_ms']['p50'], 1)} / {tr(c['completion_ms']['p99'], 1)}",
                   f"{tr(c['queue_wait_ms']['p50'], 1)}", f"{tr(c['worker_treeshap_ms']['p50'], 2)}"] for n, c in conds],
                 ["Koşul", "İlk yanıt p50 / p99 (ms)", "Sonucun gelmesi\np50 / p99 (ms)", "Kuyrukta\nbekleme p50", "TreeSHAP\np50 (ms)"],
                 d, "T2_yuksuz_ve_patlama", "Yüksüz ve patlama koşumları", cond, col_widths=[2.6, 1.9, 1.9, 1.2, 1.1])
    out += table([[n, tr(S[k]["components_ms"]["wall_ms"]["p50"], 2), tr(S[k]["components_ms"]["wall_ms"]["p99"], 2),
                   _pct(S[k]["share_over_3ms"]), tr(S[k]["components_ms"]["svc_predict"]["p50"], 3),
                   tr(S[k]["components_ms"]["redis_ms"]["p50"], 3)] for n, k in zip(names, keys)],
                 ["Koşul", "p50", "p99", "> 3 ms", "XGBoost\nkararı p50", "Redis\nistemci p50"], d, "T3_bilesen_dokumu",
                 "Sunulamayan isteğin ilk yanıtı: koşullara göre (ms)",
                 "Redis sunucusu komutları ~5 µs'de işliyor; istek başına 2 gidiş-dönüş · gc etkisiz",
                 col_widths=[3.8, 0.8, 0.8, 0.8, 1.1, 1.1])
    out += table([[pl["label"], f"{pl['completed']}/{pl['n_tasks']}", pl["task_errors"],
                   tr(pl["throughput_per_s"], 1) if pl["completed"] else "—"] for pl in pools],
                 ["Havuz", "Tamamlanan", "Hata", "Görev/sn"], d, "T4_worker_havuzlari", "Worker havuzu karşılaştırması",
                 f"Zaman aşımı {tr(WP['conditions']['timeout_seconds'], 0)} sn · Apple M1, 8 GB", col_widths=[3.6, 1.3, 0.8, 1.1],
                 highlight_rows=[len(pools) - 1])
    on = np.array([[r["wall_ms"] for r in run["first_requests"]] for run in WU["on"]])
    off = np.array([[r["wall_ms"] for r in run["first_requests"]] for run in WU["off"]])
    out += table([[f"{i + 1}. istek", " · ".join(tr(v, 1) for v in off[:, i]), " · ".join(tr(v, 1) for v in on[:, i])] for i in range(off.shape[1])]
                 + [["Servis kurulumu", " · ".join(tr(r["service_build_s"], 2) for r in WU["off"]) + " sn",
                     " · ".join(tr(r["service_build_s"], 2) for r in WU["on"]) + " sn"]],
                 ["", "Isıtma kapalı (3 tekrar, ms)", "Isıtma açık (3 tekrar, ms)"], d, "T5_baglanti_isitma",
                 "Bağlantı ısıtma: yeni servisin ilk istekleri", "Her tekrar yeni bir süreçte", col_widths=[1.6, 2.6, 2.6])
    msg, mem, dd = A4["message"], A4["memory"], A4["dedup"]
    out += table([["Kuyruk mesajı (msgpack / JSON)", f"{tr_int(msg['msgpack_bytes'])} / {tr_int(msg['json_bytes'])} bayt"],
                  ["Broker'da kayıt başına bellek", f"~{tr(mem['broker_bytes_per_record_est'] / 1024, 1)} KB → 512 MB'ta ~250 bin istek"],
                  ["Worker başına RSS", " · ".join(f"{tr(v, 0)} MB" for v in mem["worker_rss_mb"].values())],
                  ["Dedup: tekrar gönderilen sunulamayan başvuru", f"{dd['repeat_final_from_dedup']} / {dd['first_pending']} kuyruğa gitmeden final"],
                  ["Worker SHAP'ı = süreç içi TreeSHAP (bit düzeyinde)", f"{tr_int(A4['parity']['worker_shap_bit_exact'])} / {tr_int(A4['parity']['worker_shap_bit_exact'] + A4['parity']['worker_shap_mismatch'])}"],
                  ["Karar ve sunulma durumu = adım 13", f"%{tr(100 * A4['parity']['decision_equal'], 0)} / %{tr(100 * A4['parity']['served_equal'], 0)}"]],
                 ["Ölçüm", "Değer"], d, "T6_mesaj_bellek_parite", "Mesaj, bellek, dedup ve doğruluk",
                 "4 worker'lı koşum", col_widths=[4.0, 3.2])
    _readme(d, "Adım 15 — Celery, iki Redis ve msgpack: asenkron mimari, rapor çıktıları",
            "Üretim: `benchmark.async_check`, `benchmark.latency_breakdown` (+ `cold`), `benchmark.worker_pool_check` (ölçüm); "
            "`benchmark.export_results step15`; `benchmark.generate_reports step15`. Ayrıntılı anlatım: "
            "[step15_results.md](../../mdDosyalari/step15_results.md); kararlar K18.",
            [("F1_akis_semasi.png", "Senkron ve asenkron akış", "Mimari"),
             ("F2_ilk_yanit_sync_async.png", "Aynı koşullarda ilk yanıt: sync ↔ async", "Ana sonuç"),
             ("F3_kuyruk_birikimi.png", "Yüksüz/patlama, 4/1 worker: ilk yanıt sabit, sonuç gecikiyor", "Asenkron mimarinin özü"),
             ("F4_bilesen_dokumu.png", "Bekleyen isteğin süresinin bileşenleri, beş koşul", "1,5–5,7 ms incelemesi"),
             ("F5_islemci_bosta_uyuma.png", "Ayırt edici deney: sleep ↔ meşgul bekleme", "Ölçüm yöntemi (K19 kuralı)"),
             ("F6_worker_havuzlari.png", "prefork / threads / solo karşılaştırması", "Tasarım kararı (K18)"),
             ("F7_baglanti_isitma.png", "Isıtmanın ilk isteklere etkisi", "İyileştirme"),
             ("F8_yuk_altinda_beklenti.png", "Kuyruk modeliyle yük altında beklenen fark (ölçüm değil)", "Tartışma / adım 22–23 hipotezi")],
            [("T1_kararlar", "K18 kararları"), ("T2_yuksuz_ve_patlama", "Yüksüz ve patlama koşumları"),
             ("T3_bilesen_dokumu", "Koşullara göre süre ve bileşenler"), ("T4_worker_havuzlari", "Havuz karşılaştırması"),
             ("T5_baglanti_isitma", "Isıtma"), ("T6_mesaj_bellek_parite", "Mesaj, bellek, dedup, parite")],
            [("step15_async_report_{4w,1w}.json", "async_check özetleri"), ("step15_latency_breakdown.json", "Süre ayrıştırması (7 koşul + saf CPU)"),
             ("step15_warm_up.json", "Isıtma açık/kapalı soğuk başlangıç"), ("step15_worker_pools.json", "Havuz karşılaştırması (yeniden ölçüldü)"),
             ("provenance.json", "Aktarılan dosyaların kaynağı")])
    return out
