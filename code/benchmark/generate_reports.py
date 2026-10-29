"""Rapor görselleri ve tabloları — YALNIZCA kayıtlı veriden üretir, ölçüm yapmaz (K19).

  .venv/bin/python -m benchmark.generate_reports                # bütün adımlar
  .venv/bin/python -m benchmark.generate_reports step09 step13 step15 step16 step17 step18 step19 step20 step21

Her adım bir fonksiyon. Girdi: results/<adım>/data/*. Çıktı: results/<adım>/{figures,tables}/ ve
results/<adım>/README.md (her çıktının ne gösterdiği). Stil: benchmark/report_style.py.
"""
import json
import sys

import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from benchmark.report_style import (GRID, SURFACE, NEUTRAL, RESULTS_DIR, SEQ_BLUE, SERIES, TEXT, TEXT_2, apply_style, src_note,
                                    finish, plt, step_dirs, table, tr, tr_axis, tr_int)

# ======================================================================== adım 16
STEP16 = "step16_iki_asamali_model"

# Kararlar ve hata kaydı: ILERLEME.md → K20 ve adım 16 raporuyla aynı içerik (belge tablosu, ölçüm değil)
STEP16_DECISIONS = [
    ["Adım 16 ile 17'nin sınırı", "Nihai yapı + basit sevkiyat", "Kayıtlar spec'in son yapısına (sıralı küme)\nyazılır; adım 17 yalnızca sevkiyatı değiştirir"],
    ["was_updated ne zaman true?", "Ana neden değişince", "Kritik tutarsızlıkla aynı; ilk-3 kümesi tanımı\nsunulanların ~%87'sinde bildirim üretirdi"],
    ["Örnekleme (oran < 1)", "Başvuru içeriğinin özeti", "Deterministik, iç içe (0,1 ⊂ 0,25 ⊂ 0,5),\nsüreçler arası durum yok"],
    ["Bildirim kanalı", "Broker'da olay akışı,\naynı pipeline", "XADD ~1 µs, ek gidiş-dönüş yok,\nistek yolunda değil (ölçüldü)"],
]
STEP16_BUGS = [
    ["Sürüm uyuşmazlığı ayrımı numpy\ndizili sözlükleri karşılaştırıyordu", "Kod yazılırken\n(çalıştırmadan önce)", "Doğrulama görevi çalışma\nanında hata verirdi", "İndeksle ayırma"],
    ["Doğrulama worker'ı benchmark\npaketini bulamadı", "Gerçek worker testi\n(test_real_verify_worker…)", "Doğrulama hiç çalışmazdı", "Metrikler app/core/'a taşındı\n(çalışan sistem ölçüm koduna\nbağlı olmamalı)"],
    ["Worker 'hazır mı' denetimi eski\nlog satırlarını okuyordu (adım 15)", "Kod incelemesi", "Bekleme, worker hazır\nolmadan bitebilirdi", "Yalnızca yeni log satırlarına\nbakılıyor"],
]


def _load16(d):
    R = pd.read_csv(d["data"] / "step16_verification.csv")
    rep = json.loads((d["data"] / "step16_verification.json").read_text())
    T = pd.read_csv(d["data"] / "step16_response_times.csv")
    C = pd.read_csv(d["data"] / "step16_treeshap_costs.csv")
    return R, rep, T, C


def _cond16(rep):
    c = rep["conditions"]
    return (f"{tr_int(c['n_requests'])} test başvurusu · {sum(w.startswith('urgent') for w in c['workers'])} acil + "
            f"{sum(w.startswith('verify') for w in c['workers'])} doğrulama worker'ı · toplu boyut "
            f"{c['verify_batch_size']} · Apple M1, 8 GB · model {c['model_version']}")


def _flow_diagram(path, cond):
    fig, ax = plt.subplots(figsize=(11, 5.0))
    ax.set_xlim(0, 11)
    ax.set_ylim(0.35, 5.1)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc="#ffffff", ec=color, lw=1.6))
        ax.text(x + 0.15, y + h - 0.22, title, fontsize=9.5, fontweight="bold", color=TEXT, va="top")
        ax.text(x + 0.15, y + h - 0.55, body, fontsize=8.3, color=TEXT_2, va="top", linespacing=1.35)

    def arrow(x1, y1, x2, y2, label=None, dy=0.12):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.2,
                                     color=TEXT_2))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, fontsize=8, color=TEXT_2, ha="center")

    box(0.2, 3.3, 2.5, 1.7, "1. İstek (API)", "önişleme → karar →\nKD-Tree + marj kapısı\nön açıklama sunulabiliyor", SERIES[0])
    box(3.2, 3.3, 2.6, 1.7, "2. Yanıt (hemen)", "stage: preliminary\nverification_status: queued\n~0,75 ms", SERIES[0])
    box(3.2, 0.5, 2.6, 2.1, "3. Tek Redis gidiş-dönüşü", "sonuç kaydı (HSET+EXPIRE)\n+ bekleyen doğrulama\n(ZADD, skor = zaman)\nörnekleme: u < verification_rate", NEUTRAL)
    box(6.3, 0.5, 2.1, 2.1, "4. Sevkiyat", "en eski ≤500 kayıt\n→ shap.verify kuyruğu\n(adım 16: elle drain;\nadım 17: Beat + kilit)", NEUTRAL)
    box(8.7, 0.5, 2.1, 2.1, "5. Doğrulama worker'ı", "toplu TreeSHAP\n(1,5 ms/başvuru)\n→ discrepancy\n→ tek pipeline yazma", SERIES[1])
    box(8.7, 3.3, 2.1, 1.7, "6. GET /explanation", "stage: final\nkendi top_reasons'ı\nwas_updated\n+ bildirim (ana neden değişti)", SERIES[1])
    arrow(2.7, 4.15, 3.2, 4.15)
    arrow(1.45, 3.3, 3.2, 1.55)
    ax.text(1.95, 2.25, "aynı anda", fontsize=8, color=TEXT_2, ha="right")
    arrow(5.8, 1.55, 6.3, 1.55)
    arrow(8.4, 1.55, 8.7, 1.55)
    arrow(9.75, 2.6, 9.75, 3.3, "kayda yazılır", dy=0)
    finish(fig, path, "İki aşamalı açıklama modelinin akışı (adım 16)",
           "Kullanıcı ön açıklamayı hemen alır; kendi gerçek açıklaması arka planda gelir.",
           "Kod: app/api/service.py, app/tasks/verification.py, app/tasks/celery_tasks.py · Süreler: " + cond)


def step16() -> list:
    apply_style()
    d = step_dirs(STEP16)
    R, rep, T, C = _load16(d)
    cond = _cond16(rep)
    src = src_note(STEP16, "step16_verification.csv")
    out = []

    # F1 — akış şeması
    p = d["figures"] / "F1_akis_semasi.png"
    _flow_diagram(p, cond)
    out.append(p)

    # F2 — canlı ↔ çevrimdışı kritik tutarsızlık, gruplara göre
    L = rep["live_discrepancy"]
    groups = [("all", "Tümü"), ("accept", "Onay ağacı"), ("reject", "Red ağacı"),
              ("near_boundary", "Sınıra yakın"), ("far", "Sınırdan uzak")]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    x = np.arange(len(groups))
    w = 0.36
    live = [100 * L[k]["critical_discrepancy"] for k, _ in groups]
    off = [100 * L[k]["offline_critical_discrepancy"] for k, _ in groups]
    ax.bar(x - w / 2 - 0.01, live, w, color=SERIES[0], label="Canlı doğrulama (adım 16)", edgecolor="white", lw=1.5)
    ax.bar(x + w / 2 + 0.01, off, w, color=SERIES[1], label="Çevrimdışı ölçüm (adım 13), aynı başvurular",
           edgecolor="white", lw=1.5)
    for i, v in enumerate(live):
        ax.text(x[i], max(live[i], off[i]) + 0.8, f"%{tr(v)}", ha="center", fontsize=9, color=TEXT,
                bbox=dict(fc=SURFACE, ec="none", pad=1.2))
    ax.axhline(25, color=NEUTRAL, lw=1, ls="--", label="Kapı hedefi (%25, val üzerinde seçildi)")
    ax.set_xticks(x, [f"{g}\n(n={tr_int(L[k]['n'])})" for k, g in groups])
    ax.set_ylabel("Kritik tutarsızlık (%)")
    ax.set_ylim(0, 38)
    tr_axis(ax)
    ax.legend(loc="upper left")
    p = d["figures"] / "F2_canli_cevrimdisi_tutarsizlik.png"
    finish(fig, p, "Canlı doğrulama, çevrimdışı ölçümle birebir aynı tutarsızlığı buluyor", cond, src)
    out.append(p)

    # F3 — parite matrisi (canlı ↔ çevrimdışı, ana neden değişti mi?)
    m = pd.crosstab(R.top1_changed.map({True: "değişti", False: "değişmedi"}),
                    R.offline_top1_changed.map({True: "değişti", False: "değişmedi"})).reindex(
        index=["değişmedi", "değişti"], columns=["değişmedi", "değişti"], fill_value=0)
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    ax.grid(False)
    vals = m.values
    ax.imshow(vals, cmap=plt.matplotlib.colors.ListedColormap([SURFACE_CELL := "#f3f6fb", SEQ_BLUE[3]]),
              vmin=0, vmax=1, aspect="equal")
    ax.imshow((vals > 0).astype(float), cmap=plt.matplotlib.colors.ListedColormap(["#f3f6fb", "#cde2fb"]),
              vmin=0, vmax=1)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, tr_int(int(vals[i, j])), ha="center", va="center", fontsize=16, fontweight="bold",
                    color=TEXT)
    ax.set_xticks([0, 1], ["değişmedi", "değişti"])
    ax.set_yticks([0, 1], ["değişmedi", "değişti"])
    ax.set_xlabel("Çevrimdışı ölçüm (adım 13): ana neden")
    ax.set_ylabel("Canlı doğrulama (adım 16): ana neden")
    for s in ax.spines.values():
        s.set_visible(False)
    agree = rep["parity_with_step13"]["top1_changed_agreement"]
    p = d["figures"] / "F3_parite_matrisi.png"
    finish(fig, p, f"Satır satır uyum: %{tr(100 * agree)} ({tr_int(len(R))} başvuru)",
           "Köşegen dışı hücreler uyuşmazlık; ikisi de 0", src)
    out.append(p)

    # F4 — ana neden geçişleri (bildirim üretilen başvurular)
    U = R[R.was_updated]
    top = pd.concat([U.preliminary_top1, U.final_top1]).value_counts().index[:6].tolist()
    norm = lambda s: s if s in top else "Diğer"  # noqa: E731
    order = top + (["Diğer"] if (~U.preliminary_top1.isin(top) | ~U.final_top1.isin(top)).any() else [])
    M = pd.crosstab(U.preliminary_top1.map(norm), U.final_top1.map(norm)).reindex(index=order, columns=order,
                                                                                  fill_value=0)
    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    ax.grid(False)
    cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#f3f6fb"] + SEQ_BLUE[1:6])
    ax.imshow(M.values, cmap=cmap, aspect="auto")
    vmax = M.values.max()
    for i in range(len(order)):
        for j in range(len(order)):
            v = int(M.values[i, j])
            if i == j and order[i] != "Diğer":
                ax.text(j, i, "—", ha="center", va="center", fontsize=9, color=TEXT_2)
            elif v:
                ax.text(j, i, str(v), ha="center", va="center", fontsize=9,
                        color="white" if v > 0.55 * vmax else TEXT)
    ax.set_xticks(range(len(order)), order, rotation=30, ha="right")
    ax.set_yticks(range(len(order)), order)
    ax.set_xlabel("Gerçek açıklamadaki ana neden (doğrulama sonrası)")
    ax.set_ylabel("Ön açıklamadaki ana neden (gösterilen)")
    for s in ax.spines.values():
        s.set_visible(False)
    p = d["figures"] / "F4_ana_neden_gecisleri.png"
    finish(fig, p, f"Bildirim üretilen {len(U)} başvuruda ana neden nasıl değişti?",
           "Hücre: ön açıklamadaki ana neden (satır) → gerçek ana neden (sütun) sayısı. En sık 6 öznitelik, "
           "kalanlar 'Diğer'", src)
    out.append(p)

    # F5 — açıklama benzerliği dağılımları (ana neden değişen / değişmeyen)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, col, lab in ((axes[0], "cosine", "Kosinüs benzerliği"), (axes[1], "kendall_tau", "Kendall τ")):
        lo_ = np.floor(R[col].min() * 20) / 20 if col == "kendall_tau" else min(R[col].min(), 0)
        hi_ = np.ceil(R[col].max() * 20) / 20 if col == "kendall_tau" else 1
        bins = np.linspace(lo_, hi_, 31)
        for k, (flag, name) in enumerate(((False, "Ana neden aynı"), (True, "Ana neden değişti"))):
            v = R[R.top1_changed == flag][col]
            ax.hist(v, bins=bins, histtype="step", lw=2, color=SERIES[k],
                    label=f"{name} (n={tr_int(len(v))}, medyan {tr(v.median(), 2)})", density=True)
        ax.set_xlabel(lab + (" (dar aralık; değerler 0,6–0,9 arasında)" if col == "kendall_tau" else ""))
        ax.set_ylabel("Yoğunluk")
        tr_axis(ax, "x")
        tr_axis(ax, "y")
        ax.set_ylim(0, ax.get_ylim()[1] * 1.35)
        ax.legend(loc="upper left")
    p = d["figures"] / "F5_benzerlik_dagilimlari.png"
    finish(fig, p, "Ön açıklama ile gerçek açıklamanın benzerliği", cond, src)
    out.append(p)

    # F6 — doğrulama oranı ödünleşimi (iki ayrı panel, tek eksen kuralı)
    S = rep["sampling"]
    rates = sorted(float(r) for r in S)
    per_item = rep["cost"]["verify_treeshap_per_item_ms"]["p50"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    work = [1000 * r * per_item / 1000 for r in rates]                   # 1.000 sunulan başına TreeSHAP sn
    wrong = [100 * S[str(r) if str(r) in S else f"{r}"]["unverified_wrong_top1_share_of_served"] for r in rates]
    axes[0].plot(rates, work, marker="o", ms=8, color=SERIES[0])
    for r, v in zip(rates, work):
        axes[0].annotate(f"{tr(v, 2)} sn", (r, v), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5)
    axes[0].set_xlabel("verification_rate")
    axes[0].set_ylabel("Doğrulama işi (CPU sn)\n1.000 ön açıklama başına")
    axes[0].set_title("Maliyet: doğrulama işi orana doğrusal")
    axes[1].plot(rates, wrong, marker="o", ms=8, color=SERIES[1])
    for r, v in zip(rates, wrong):
        axes[1].annotate(f"%{tr(v)}", (r, v), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5)
    axes[1].set_xlabel("verification_rate")
    axes[1].set_ylabel("Düzeltilmeden kalan yanlış ana neden\n(sunulanların %'si)")
    axes[1].set_title("Bedel: hiç fark edilmeyen yanlış ana neden")
    for ax in axes:
        ax.set_xticks(rates, [tr(r, 2) for r in rates])
        tr_axis(ax, "y")
    axes[0].set_ylim(0, max(work) * 1.25)
    axes[1].set_ylim(0, max(wrong) * 1.3)
    p = d["figures"] / "F6_dogrulama_orani_odunlesimi.png"
    finish(fig, p, "Doğrulama oranı: hesaplama maliyeti ↔ hukuki güvence", cond,
           f"{src} · toplu doğrulamada başvuru başına {tr(per_item, 2)} ms TreeSHAP")
    out.append(p)

    # F7 — düşük oranda tahmin yansız mı?
    fig, ax = plt.subplots(figsize=(8, 4.4))
    est = [100 * S[str(r)]["estimated_critical"] for r in rates]
    lo = [100 * (S[str(r)]["estimated_critical"] - S[str(r)]["ci95"][0]) for r in rates]
    hi = [100 * (S[str(r)]["ci95"][1] - S[str(r)]["estimated_critical"]) for r in rates]
    true = 100 * S["1.0"]["true_critical"]
    ax.axhline(true, color=NEUTRAL, lw=1.2, ls="--")
    ax.text(0.30, true + 0.35, f"gerçek oran %{tr(true)}", fontsize=8.5, color=TEXT_2)
    ax.errorbar(rates, est, yerr=[lo, hi], fmt="o", ms=8, capsize=5, color=SERIES[0], lw=1.6,
                label="Örneklemden tahmin, %95 güven aralığı")
    for r, v, s in zip(rates, est, [S[str(r)]["n_verified"] for r in rates]):
        ax.annotate(f"%{tr(v)}\n(n={tr_int(s)})", (r, v), textcoords="offset points", xytext=(12, -10), fontsize=8,
                    bbox=dict(fc=SURFACE, ec="none", pad=1.0))
    ax.set_xscale("log")
    ax.set_xticks(rates, [tr(r, 2) for r in rates])
    ax.minorticks_off()
    ax.set_xlabel("verification_rate (log ölçek)")
    ax.set_ylabel("Kritik tutarsızlık (%)")
    tr_axis(ax)
    ax.legend(loc="lower right")
    p = d["figures"] / "F7_orneklem_yansizlik.png"
    finish(fig, p, "Doğrulama oranı düşükken de tutarsızlık yansız tahmin ediliyor (K17)", cond, src)
    out.append(p)

    # F8 — maliyet: TreeSHAP başvuru başına (tekil ↔ toplu) ve ön açıklama yanıtı (kayıtlı ↔ kayıtsız)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    u = C[C.kind == "acil hat (tekil)"].ms_per_item
    b = C[C.kind == "doğrulama (toplu)"]
    ax = axes[0]
    meds = [u.median(), b.ms_per_item.median()]
    ax.bar([0, 1], meds, 0.5, color=[SERIES[1], SERIES[0]], edgecolor="white")
    q5, q95 = np.percentile(u, [5, 95])
    ax.plot([0, 0], [q5, q95], color=TEXT, lw=1.4)
    ax.plot([-0.06, 0.06], [q95, q95], color=TEXT, lw=1.4)
    ax.plot([-0.06, 0.06], [q5, q5], color=TEXT, lw=1.4)
    ax.scatter(np.ones(len(b)), b.ms_per_item, s=36, color=TEXT, marker="D", zorder=3)
    ax.text(0.08, q95, f" p95 {tr(q95, 2)}", va="center", fontsize=8, color=TEXT_2)
    for xx, m_ in zip([0, 1], meds):
        ax.text(xx, m_ / 2, f"{tr(m_, 2)} ms", ha="center", va="center", fontsize=10, color="white",
                fontweight="bold")
    ax.set_ylim(0, max(q95, b.ms_per_item.max()) * 1.35)
    ax.set_xticks([0, 1], [f"Acil hat, tekil\n(n={tr_int(len(u))}; çizgi: p5–p95)",
                           f"Doğrulama, toplu\n({len(b)} toplu iş: {', '.join(str(int(s)) for s in b.batch_size)}; ◆ = iş)"])
    ax.set_ylabel("Başvuru başına TreeSHAP (ms)")
    ax.set_title(f"Toplu doğrulama {tr(meds[0] / meds[1], 2)}× ucuz")
    tr_axis(ax, "y")
    n_out = int((u > ax.get_ylim()[1]).sum())
    if n_out:
        ax.text(0.99, 0.97, f"ölçek dışı {n_out} tekil istek (en büyük {tr(u.max(), 1)} ms)",
                transform=ax.transAxes, ha="right", va="top", fontsize=7.5, color=TEXT_2)
    ax = axes[1]
    pcts = [50, 95, 99]
    for k, (rate, name) in enumerate(((0.0, "Doğrulama kaydı yok (oran 0)"), (1.0, "Doğrulama kaydı var (oran 1)"))):
        v = T[T.verification_rate == rate].response_ms
        q = np.percentile(v, pcts)
        xs = np.arange(len(pcts)) + (k - 0.5) * 0.22
        ax.scatter(xs, q, s=70, color=SERIES[[1, 0][k]], label=name, zorder=3)
        for xx, qq in zip(xs, q):
            ax.text(xx, qq + 0.06, tr(qq, 2), ha="center", fontsize=8)
    ax.set_xticks(range(len(pcts)), [f"p{p}" for p in pcts])
    ax.set_ylabel("Ön açıklama yanıt süresi (ms)")
    ax.set_title("Doğrulama kaydı yanıtı yavaşlatmıyor")
    ax.set_ylim(0, float(T.groupby("verification_rate").response_ms.quantile(0.99).max()) * 1.35)
    tr_axis(ax, "y")
    ax.legend(loc="upper left")
    p = d["figures"] / "F8_maliyet.png"
    finish(fig, p, "İki aşamalı modelin maliyeti", cond + " · yanıt süreleri: worker'lar boşta, arka arkaya",
           "Kaynak: data/step16_treeshap_costs.csv, data/step16_response_times.csv")
    out.append(p)

    # F9 — iş hacmi: istekler nereye gitti?
    c = rep["counts"]
    n_up = rep["notifications"]["stream_events"]
    labels = ["Gelen istek", "Ön açıklama sunuldu", "Doğrulama kaydı yazıldı", "Doğrulandı",
              "Bildirim (ana neden değişti)", "Acil kuyruğa (sunulamadı)"]
    vals = [c["requests"], c["served"], c["pending_verifications_written"], c["verified"], n_up,
            c["requests"] - c["served"]]
    fig, ax = plt.subplots(figsize=(9, 3.9))
    y = np.arange(len(labels))[::-1]
    ax.barh(y, vals, 0.6, color=[SERIES[0]] * 5 + [SERIES[1]], edgecolor="white")
    for yy, v in zip(y, vals):
        ax.text(v + 30, yy, f"{tr_int(v)}  (%{tr(100 * v / c['requests'])})", va="center", fontsize=9)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, c["requests"] * 1.25)
    ax.set_xlabel("İstek sayısı")
    ax.grid(axis="y", visible=False)
    tr_axis(ax, "x")
    p = d["figures"] / "F9_is_hacmi.png"
    finish(fig, p, "İsteklerin iki aşamalı modeldeki yolu", cond, src)
    out.append(p)

    # ---------------------------------------------------------------- tablolar (PNG + Markdown)
    par = rep["parity_with_step13"]
    out += table([["Gelen istek", tr_int(c["requests"])],
                  ["Ön açıklama sunulan", f"{tr_int(c['served'])} (%{tr(100 * c['served'] / c['requests'])})"],
                  ["Doğrulama kaydı yazılan / sevk edilen / doğrulanan",
                   f"{tr_int(c['pending_verifications_written'])} / {tr_int(c['dispatched'])} / {tr_int(c['verified'])}"],
                  ["Toplu işler", ", ".join(str(int(s)) for s in b.batch_size)],
                  ["Sevkiyattan sonra hepsinin doğrulanması", f"{tr(c['verify_seconds_after_dispatch'], 2)} sn"],
                  ["Adım 13 ile satır satır uyum (ana neden)", f"%{tr(100 * par['top1_changed_agreement'])} ({par['n_disagree']} uyuşmazlık)"],
                  ["Canlı kritik tutarsızlık", f"%{tr(100 * L['all']['critical_discrepancy'])}"],
                  ["Bildirim / ana nedeni değişen", f"{rep['notifications']['stream_events']} / {rep['notifications']['top1_changed']}"]],
                 ["Ölçüm", "Değer"], d, "T1_olcum_ozeti", "Adım 16 — ölçüm özeti", cond,
                 col_widths=[4.2, 3.2], highlight_rows=[5])
    out += table([[g, tr_int(L[k]["n"]), f"%{tr(100 * L[k]['critical_discrepancy'])}",
                   f"%{tr(100 * L[k]['offline_critical_discrepancy'])}", f"%{tr(100 * L[k]['topk_set_changed'])}",
                   tr(L[k]["mean_cosine"], 3)] for k, g in groups],
                 ["Grup", "Doğrulanan", "Canlı kritik\ntutarsızlık", "Adım 13\n(aynı başvurular)",
                  "İlk-3 kümesi\ndeğişti", "Ortalama\nkosinüs"], d, "T2_canli_tutarsizlik",
                 "Canlı doğrulama sonuçları — gruplara göre", cond, col_widths=[1.8, 1.2, 1.3, 1.4, 1.3, 1.1])
    out += table([[tr(r, 2), tr_int(S[str(r)]["n_verified"]),
                   f"%{tr(100 * S[str(r)]['estimated_critical'])} (%{tr(100 * S[str(r)]['ci95'][0])}–%{tr(100 * S[str(r)]['ci95'][1])})",
                   f"%{tr(100 * S[str(r)]['true_critical'])}", f"%{tr(100 * S[str(r)]['unverified_wrong_top1_share_of_served'])}",
                   f"{tr(1000 * r * per_item / 1000, 2)} sn"] for r in sorted(rates, reverse=True)],
                 ["Oran", "Doğrulanan", "Tahmin (%95 GA)", "Gerçek", "Düzeltilmeden\nkalan", "1.000 sunulan\nbaşına iş"],
                 d, "T3_dogrulama_orani", "Doğrulama oranı: yansız tahmin, bedel ve maliyet", cond,
                 col_widths=[0.8, 1.1, 2.2, 0.9, 1.3, 1.3])
    ov = rep["served_response_overhead_ms"]
    xc = rep["notification_write_cost"]
    out += table([["TreeSHAP, acil hat (tekil), p50", f"{tr(u.median(), 2)} ms"],
                  ["TreeSHAP, doğrulama (toplu), başvuru başına", f"{tr(b.ms_per_item.median(), 2)} ms"],
                  ["Toplu işleme kazancı", f"{tr(u.median() / b.ms_per_item.median(), 2)}×"],
                  ["Ön açıklama yanıtı p50 / p99, doğrulama kaydıyla", f"{tr(ov['1.0']['p50'], 2)} / {tr(ov['1.0']['p99'], 2)} ms"],
                  ["Ön açıklama yanıtı p50 / p99, kayıtsız", f"{tr(ov['0.0']['p50'], 2)} / {tr(ov['0.0']['p99'], 2)} ms"],
                  ["Doğrulama worker'ı işleme hızı (1 süreç)",
                   f"~{tr_int(int(round(c['verified'] / c['verify_seconds_after_dispatch'])))} başvuru/sn"]],
                 ["Kalem", "Değer"], d, "T4_maliyet", "İki aşamalı modelin maliyeti", cond, col_widths=[4.4, 2.4])
    out += table([[k, f"{tr(v['p50'], 3)} / {tr(v['p99'], 3)} ms"] for k, v in xc["client_ms"].items()]
                 + [["Redis sunucusunda XADD / HSET / EXPIRE",
                     f"{tr(xc['server_usec_per_call']['xadd'], 2)} / {tr(xc['server_usec_per_call']['hset'], 2)} / "
                     f"{tr(xc['server_usec_per_call']['expire'], 2)} µs"],
                    ["Olay başına bellek", f"~{tr_int(int(xc['bytes_per_event']))} bayt (100 bin sınır → ~"
                                           f"{tr(100000 * xc['bytes_per_event'] / 2**20, 0)} MB)"]],
                 ["Yazma biçimi (broker Redis)", "İstemci süresi p50 / p99"], d, "T5_bildirim_maliyeti",
                 "Bildirim akışı broker Redis'i yavaşlatır mı? (kullanıcı sorusu)",
                 "Bildirimi istek yolu değil doğrulama worker'ı yazar; doğrulama sonucuyla aynı pipeline'da gider.",
                 col_widths=[3.8, 3.0])
    out += table(STEP16_DECISIONS, ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T6_kararlar",
                 "Adım 16 kararları (ILERLEME.md → K20)", col_widths=[2.2, 2.0, 3.6], align=["left"] * 3)
    out += table(STEP16_BUGS, ["Hata", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T7_hata_kaydi",
                 "Adım 16'da bulunan ve düzeltilen hatalar", col_widths=[2.6, 1.9, 1.8, 2.3], align=["left"] * 4)
    _readme16(d, rep)
    _results_index()
    return out


def _readme16(d, rep):
    txt = f"""# Adım 16 — İki aşamalı açıklama modeli: rapor çıktıları

Üretim: `.venv/bin/python -m benchmark.verification_check` (ölçüm + bu çıktılar) ya da yalnızca görseller için
`.venv/bin/python -m benchmark.generate_reports step16`. Koşullar: {_cond16(rep)}.
Ayrıntılı anlatım: [ILERLEME.md → Adım 16](../../mdDosyalari/ILERLEME.md), kararlar: K20.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_akis_semasi.png` | İsteğin iki aşamalı modeldeki yolu: ön açıklama → doğrulama kaydı → sevkiyat → toplu doğrulama → GET | Yöntem / mimari |
| `F2_canli_cevrimdisi_tutarsizlik.png` | Gruplara göre canlı kritik tutarsızlık ve aynı başvurularda adım 13 sonucu; kapı hedefi | Bulgular: canlı denetim doğru ölçüyor |
| `F3_parite_matrisi.png` | Her başvuruda "ana neden değişti mi?" canlı ↔ çevrimdışı (2×2) | Doğrulama: uyum %100 |
| `F4_ana_neden_gecisleri.png` | Bildirim üretilen başvurularda gösterilen ana neden → gerçek ana neden | Tartışma: hangi nedenler yer değiştiriyor |
| `F5_benzerlik_dagilimlari.png` | Ana neden değişen/değişmeyenlerde kosinüs ve Kendall τ dağılımı | Bulgular: tutarsızlığın niteliği |
| `F6_dogrulama_orani_odunlesimi.png` | Doğrulama oranı ↔ doğrulama işi ve düzeltilmeden kalan yanlış ana neden | Ödünleşim (spec: hukuki güvence ↔ maliyet) |
| `F7_orneklem_yansizlik.png` | Düşük oranda örneklemden tahmin ve %95 güven aralığı ↔ gerçek oran | K17: denetim değeri |
| `F8_maliyet.png` | Tekil ↔ toplu TreeSHAP; ön açıklama yanıtı doğrulama kaydıyla ↔ kayıtsız | Maliyet |
| `F9_is_hacmi.png` | İsteklerin nereye gittiği (sunulan, doğrulanan, bildirim, acil kuyruk) | Sistem davranışı |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_olcum_ozeti` | Sayılar, uyum, canlı tutarsızlık, bildirim |
| `T2_canli_tutarsizlik` | Gruplara göre canlı ↔ çevrimdışı tutarsızlık, ilk-3, kosinüs |
| `T3_dogrulama_orani` | Oran → tahmin (GA), gerçek, düzeltilmeden kalan, maliyet |
| `T4_maliyet` | TreeSHAP tekil/toplu, yanıt süresi, işleme hızı |
| `T5_bildirim_maliyeti` | Bildirim akışının broker Redis'e maliyeti (kullanıcı sorusu) |
| `T6_kararlar` | Adım 16'nın kararları (soru → karar → gerekçe) |
| `T7_hata_kaydi` | Bulunan ve düzeltilen hatalar |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step16_verification.csv` | Her doğrulama: ağaç, sınır bandı, canlı ve çevrimdışı tutarsızlık ölçüleri, ana nedenin eski/yeni hâli, toplu iş, örnekleme sayısı |
| `step16_response_times.csv` | Ön açıklama yanıt süreleri (oran 0 ve 1) |
| `step16_treeshap_costs.csv` | Acil hattaki tekil ve doğrulamadaki toplu TreeSHAP süreleri |
| `step16_verification.json` | Özet, kırılımlar ve koşullar (makine, worker'lar, oran, toplu boyut, model sürümü, git commit) |
"""
    (d["base"] / "README.md").write_text(txt, encoding="utf-8")


def _results_index():
    from benchmark.report_style import alternate_layout
    if alternate_layout():       # Docker düzeni (adım 21): yerel dizin dosyasına dokunulmaz
        return
    steps = sorted(p for p in RESULTS_DIR.iterdir() if p.is_dir())
    lines = ["# Rapor çıktıları (`results/`)", "",
             "Raporda kullanılacak bütün görseller (grafik ve tablo PNG'leri), tabloların Markdown hâlleri ve bunların",
             "üretildiği veri. Kural (kullanıcı kararı, adım 16; ILERLEME.md K19): her karşılaştırma ve her bulgu bir",
             "PNG olarak görselleştirilir; görseller yalnızca `data/` altındaki kayıtlı veriden",
             "`benchmark/generate_reports.py` ile üretilir.", "",
             "| Klasör | Konu | Grafik | Tablo |", "|---|---|---|---|"]
    for p in steps:
        nf = len(list(p.rglob("figures/*.png")))      # alt klasörler dahil (adım 20 motor_tekrari, adım 21 kolları)
        if p.name == "step24_site":                    # adım 24: ekran görüntüleri klasör kökünde
            nf = len(list(p.glob("*.png")))
        nt = len(list(p.rglob("tables/*.png")))
        title = (p / "README.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ") if (p / "README.md").exists() else p.name
        lines.append(f"| [`{p.name}/`]({p.name}/README.md) | {title} | {nf} | {nt} |")
    lines += ["", "Her klasörde: `figures/` (grafikler), `tables/` (tablolar: PNG + Markdown), `data/` (veri + koşullar),",
              "`README.md` (her çıktının ne gösterdiği ve rapordaki önerilen yeri). İstisna: `step24_site/` arayüzün ekran",
              "görüntüleri (klasör kökünde; çalışan siteden alınır, kayıtlı veriden değil)."]
    (RESULTS_DIR / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


from benchmark.reports_early import step09, step13, step15  # noqa: E402
from benchmark.reports_step17 import step17  # noqa: E402
from benchmark.reports_step18 import step18  # noqa: E402
from benchmark.reports_step19 import step19  # noqa: E402
from benchmark.reports_step20 import step20  # noqa: E402
from benchmark.reports_step21 import step21  # noqa: E402
from benchmark.reports_step22 import step22  # noqa: E402
from benchmark.reports_step23 import step23  # noqa: E402
from benchmark.reports_step24 import step24  # noqa: E402

REPORTS = {"step09": step09, "step13": step13, "step15": step15, "step16": step16, "step17": step17, "step18": step18,
           "step19": step19, "step20": step20, "step21": step21, "step22": step22, "step23": step23,
           "step24": step24}

if __name__ == "__main__":
    names = sys.argv[1:] or list(REPORTS)
    for n in names:
        for path in REPORTS[n]():
            print(path)
