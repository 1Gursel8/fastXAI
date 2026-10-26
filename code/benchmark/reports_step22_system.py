"""Adım 22 — sistem düzeyi (Docker) rapor görselleri; yalnızca results/step22_karsilastirmalar/sistem/data/ verisinden.
Veri üretimi: benchmark.system_compare (ham koşumlar) → benchmark.system_summary (özet CSV'ler)."""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import NEUTRAL, SERIES, TEXT, TEXT_2, finish, plt, step_dirs, table, tr, tr_axis, tr_int
from benchmark.reports_step22 import DOCKER, P, SYS_COLOR, SYS_LABEL, _readme, _src

STEP = "step22_karsilastirmalar/sistem"
ORDER = ["S1", "S1tek", "S2", "S2api4", "S3", "S3api4"]


def F(v, d=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else tr(v, d)


def agg(D, keys, cols):
    g = D.groupby(keys)[cols]
    m, lo, hi = g.mean(), g.min(), g.max()
    return m, lo, hi


def sistem() -> list:
    d = step_dirs(STEP)
    out, figs, tabs = [], [], []
    calib_f = d["data"] / "step22_calibration.json"
    calib = json.loads(calib_f.read_text()) if calib_f.exists() else None
    cond0 = (f"{DOCKER} · sistem konteynerleri cpuset 0–5 (6 çekirdek), istemci ayrı konteyner cpuset 6–7, 2 süreç · "
             f"koşul başına 3 tekrar (çizgi ortalama, bant en az–en çok) · adım 17/21 protokolü")

    # ---------------------------------------------------------------- kapalı döngü
    f = d["data"] / "step22_load_kapali_dongu.csv"
    if f.exists():
        K = pd.read_csv(f)
        systems = [s for s in ORDER if s in set(K.system)]
        cond = cond0 + " · kapalı döngü: her kullanıcı açıklamasını alana kadar bekler; 35 sn, ilk 5 sn ısınma"
        for name, cols, title, ylab in (
                ("F1_hazir_olma", ("ready_ms_p50", "ready_ms_p99"), "Eşzamanlı kullanıcı arttıkça açıklama ne zaman hazır?",
                 "Açıklamanın hazır olması (ms)"),
                ("F2_ilk_yanit", ("first_ms_p50", "first_ms_p99"), "Eşzamanlı kullanıcı arttıkça ilk yanıt (karar) ne zaman geliyor?",
                 "İlk yanıt (ms)")):
            fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True)
            for ax, col in zip(axes, cols):
                for s in systems:
                    g = K[K.system == s].groupby("users")[col]
                    ax.plot(g.mean().index, g.mean(), marker="o", color=SYS_COLOR[s], label=SYS_LABEL[s],
                            ls="--" if s in ("S1tek", "S2api4", "S3api4") else "-", lw=1.6)
                    ax.fill_between(g.mean().index, g.min(), g.max(), color=SYS_COLOR[s], alpha=0.12)
                ax.set_xscale("log")
                ax.set_yscale("log")
                ax.set_xlabel("Eşzamanlı kullanıcı (log)")
                ax.set_title(col.split("_")[-1], loc="left", fontsize=10)
            axes[0].set_ylabel(ylab + " — log")
            axes[0].legend(fontsize=7.5)
            p = d["figures"] / f"{name}.png"
            finish(fig, p, title, cond, _src(d, "step22_load_kapali_dongu.csv"))
            out.append(p)
        fig, axes = plt.subplots(1, 3, figsize=(14, 4.3))
        for s in systems:
            sub = K[K.system == s]
            for ax, col in zip(axes, ("throughput_rps", "cpu_cores_mean", "mem_mb_max")):
                g = sub.groupby("users")[col]
                ax.plot(g.mean().index, g.mean(), marker="o", color=SYS_COLOR[s], label=SYS_LABEL[s],
                        ls="--" if s in ("S1tek", "S2api4", "S3api4") else "-")
        for ax, yl in zip(axes, ("İşlem hızı (açıklaması hazır istek/sn)", "Sistem CPU'su (çekirdek, ortalama)",
                                 "Sistem belleği (MB, en çok)")):
            ax.set_xscale("log")
            ax.set_xlabel("Eşzamanlı kullanıcı (log)")
            ax.set_ylabel(yl)
            tr_axis(ax, "y")
        axes[0].legend(fontsize=7)
        p = d["figures"] / "F3_islem_hizi_kaynak.png"
        finish(fig, p, "İşlem hızı, CPU ve bellek: aynı 6 çekirdekte üç sistem", cond, _src(d, "step22_load_kapali_dongu.csv"))
        out.append(p)
        S3 = K[K.system.isin(["S3", "S3api4"])]
        if len(S3) and "own_true_ms_p50" in S3:
            fig, ax = plt.subplots(figsize=(10, 4.2))
            for s in ("S3", "S3api4"):
                g = S3[S3.system == s].groupby("users")
                if not len(g):
                    continue
                ax.plot(g["ready_ms_p50"].mean().index, g["ready_ms_p50"].mean(), marker="o", color=SYS_COLOR[s],
                        label=f"{SYS_LABEL[s]}: açıklama hazır p50")
                ax.plot(g["own_true_ms_p50"].mean().index, g["own_true_ms_p50"].mean(), marker="s", color=SYS_COLOR[s],
                        ls=":", label=f"{SYS_LABEL[s]}: KENDİ gerçek açıklaması p50")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel("Eşzamanlı kullanıcı (log)")
            ax.set_ylabel("ms (log)")
            ax.legend(fontsize=7.5)
            p = d["figures"] / "F4_s3_iki_sure.png"
            finish(fig, p, "S3'te iki süre: ön açıklama hemen, kişinin kendi gerçek açıklaması doğrulamayla (Beat 5 sn)",
                   cond, _src(d, "step22_load_kapali_dongu.csv"))
            out.append(p)
        m = K.groupby(["system", "users"]).mean(numeric_only=True).reset_index()
        m["o"] = m.system.map({s: i for i, s in enumerate(ORDER)})
        m = m.sort_values(["users", "o"])
        rows = [[SYS_LABEL[r.system], int(r.users), tr(r.throughput_rps, 0), F(r.first_ms_p50, 2), F(r.first_ms_p99, 1),
                 F(r.ready_ms_p50, 2), F(r.ready_ms_p95, 1), F(r.ready_ms_p99, 1), P(r.served_share),
                 F(r.cpu_cores_mean, 2), F(r.cpu_cores_peak, 2), tr_int(int(r.mem_mb_max)) if r.mem_mb_max == r.mem_mb_max else "—"]
                for _, r in m.iterrows()]
        out += table(rows, ["Sistem", "Kullanıcı", "İstek/sn", "İlk yanıt\np50 ms", "İlk yanıt\np99 ms", "Hazır\np50 ms",
                            "Hazır\np95 ms", "Hazır\np99 ms", "Ön açıklama", "CPU ort.\nçekirdek", "CPU tepe\nçekirdek",
                            "Bellek\nMB"], d, "T1_kapali_dongu", "Kapalı döngü: sistem × eşzamanlılık (3 tekrar ortalaması)",
                     cond, col_widths=[3.4, 0.8, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.8])
        figs += [("F1_hazir_olma.png", "Kapalı döngü: eşzamanlılık ↔ açıklamanın hazır olması p50 / p99"),
                 ("F2_ilk_yanit.png", "Kapalı döngü: eşzamanlılık ↔ ilk yanıt p50 / p99"),
                 ("F3_islem_hizi_kaynak.png", "İşlem hızı, CPU ve bellek"),
                 ("F4_s3_iki_sure.png", "S3: ön açıklama ↔ kendi gerçek açıklaması")]
        tabs.append(("T1_kapali_dongu", "Sistem × eşzamanlılık"))

    # ---------------------------------------------------------------- tepe profili
    f = d["data"] / "step22_load_tepe_profili.csv"
    tsf = d["data"] / "step22_load_timeseries.csv.gz"
    if f.exists():
        Tp = pd.read_csv(f)
        f4 = d["data"] / "step22_load_tepe_profili_api4.csv"
        if f4.exists():                                    # D10: API 4 süreçli kollar aynı tablolara
            Tp = pd.concat([Tp, pd.read_csv(f4)], ignore_index=True)
        TS = pd.read_csv(tsf) if tsf.exists() else pd.DataFrame()
        for prof in ("tepe_alti", "tepe_ustu"):
            sub = Tp[Tp.cond.str.endswith(prof)]
            if not len(sub):
                continue
            pr = json.loads(sub.profile.iloc[0])
            cond = cond0 + " · açık döngü profili: " + ", ".join(f"{a} {tr_int(int(b))}/sn × {c} sn" for a, b, c in pr)
            fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
            for s in [x for x in ORDER if x in set(sub.system)]:
                ts = TS[(TS.cond == f"{s}_{prof}")] if len(TS) else pd.DataFrame()
                if not len(ts):
                    continue
                g = ts.groupby("sec").median(numeric_only=True)
                axes[0].plot(g.index, g["sent"], color=SYS_COLOR[s], lw=1.2, label=SYS_LABEL[s])
                if "urgent_depth" in g:
                    axes[1].plot(g.index, g["urgent_depth"], color=SYS_COLOR[s], lw=1.2)
                axes[2].plot(g.index, g["ready_p95"], color=SYS_COLOR[s], lw=1.2)
                if "cpu_total" in g:
                    axes[3].plot(g.index, g["cpu_total"], color=SYS_COLOR[s], lw=1.2)
            start = 0
            for name, rate, secs in pr:
                if name == "tepe":
                    for ax in axes:
                        ax.axvspan(start, start + secs, color="#fde3d6", zorder=0)
                start += secs
            for ax, yl in zip(axes, ("Gönderilen istek/sn", "Acil kuyruk derinliği", "Açıklama hazır p95 (ms)",
                                     "Sistem CPU (çekirdek)")):
                ax.set_ylabel(yl, fontsize=8.5)
                tr_axis(ax, "y")
            axes[2].set_yscale("log")
            axes[3].set_xlabel("Zaman (sn; turuncu bant: tepe)")
            axes[0].legend(fontsize=7.5, ncol=3)
            p = d["figures"] / f"F5_zaman_serisi_{prof}.png"
            finish(fig, p, f"Tepe/durgunluk profili ({'tepe kapasitenin altında' if prof == 'tepe_alti' else 'tepe S2 kapasitesinin üstünde'}): "
                           f"kuyruk, gecikme ve CPU (3 tekrarın saniyelik medyanı)", cond,
                   _src(d, "step22_load_timeseries.csv.gz"))
            out.append(p)
            figs.append((f"F5_zaman_serisi_{prof}.png", f"Zaman serisi ({prof}): gönderim, acil kuyruk, hazır p95, CPU"))
        cond = cond0 + " · açık döngü tepe profilleri (kalibrasyon: step22_calibration.json)"
        fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
        profs = [p_ for p_ in ("tepe_alti", "tepe_ustu") if Tp.cond.str.endswith(p_).any()]
        systems = [s for s in ORDER if s in set(Tp.system)]
        w = 0.8 / max(1, len(systems))
        for i, s in enumerate(systems):
            for j, prof in enumerate(profs):
                r = Tp[(Tp.system == s) & Tp.cond.str.endswith(prof)]
                x = j + (i - (len(systems) - 1) / 2) * w
                axes[0].bar(x, r["tepe_ready_ms_p95"].mean(), w, color=SYS_COLOR[s], label=SYS_LABEL[s] if j == 0 else None)
                axes[1].bar(x, r["tepe_extended_cpu_cores_peak"].mean(), w, color=SYS_COLOR[s])
                axes[2].bar(x, r["all_cpu_core_seconds"].mean(), w, color=SYS_COLOR[s])
                axes[0].errorbar(x, r["tepe_ready_ms_p95"].mean(), yerr=[[r["tepe_ready_ms_p95"].mean() - r["tepe_ready_ms_p95"].min()],
                                                                        [r["tepe_ready_ms_p95"].max() - r["tepe_ready_ms_p95"].mean()]],
                                 fmt="none", ecolor=TEXT, capsize=2, lw=0.8)
        axes[0].set_yscale("log")
        for ax, yl in zip(axes, ("Tepede açıklama hazır p95 (ms, log)", "Tepe CPU (çekirdek, 1 sn; tepe + 10 sn)",
                                 "Toplam CPU (çekirdek·sn, bütün profil + boşalma)")):
            ax.set_xticks(range(len(profs)))
            ax.set_xticklabels(["tepe kapasite altı", "tepe S2 kapasitesi üstü"][:len(profs)] if profs[0] == "tepe_alti" else profs)
            ax.set_ylabel(yl, fontsize=8.5)
        axes[0].legend(fontsize=7.5)
        p = d["figures"] / "F6_tepe_karsilastirma.png"
        finish(fig, p, "Yük kaydırma (spec §7 madde 9): tepede gecikme, tepe CPU ve toplam CPU", cond,
               _src(d, "step22_load_tepe_profili.csv"))
        out.append(p)
        figs.append(("F6_tepe_karsilastirma.png", "Tepe profili: tepede hazır p95, tepe CPU, toplam CPU"))
        m = Tp.groupby(["cond", "system"]).mean(numeric_only=True).reset_index()
        rows = []
        for _, r in m.iterrows():
            prof = r.cond.split("_", 1)[1]
            s2 = m[(m.system == "S2") & (m.cond == f"S2_{prof}")]
            red = (1 - r["tepe_extended_cpu_cores_peak"] / s2["tepe_extended_cpu_cores_peak"].iloc[0]) if len(s2) else np.nan
            ratio = (r["all_cpu_core_seconds"] / s2["all_cpu_core_seconds"].iloc[0]) if len(s2) else np.nan
            rows.append([SYS_LABEL[r.system], prof, F(r.tepe_first_ms_p95, 1), F(r.tepe_ready_ms_p50, 1), F(r.tepe_ready_ms_p95, 1),
                         F(r.tepe_ready_ms_p99, 1), F(r.get("tepe_own_true_ms_p50", np.nan), 0), F(r.urgent_depth_max, 0),
                         F(r.drain_after_peak_s, 1), F(r.tepe_extended_cpu_cores_peak, 2), F(r.all_cpu_core_seconds, 0),
                         P(red) if red == red else "—", F(ratio, 3)])
        out += table(rows, ["Sistem", "Profil", "Tepe ilk\nyanıt p95", "Tepe hazır\np50", "Tepe hazır\np95", "Tepe hazır\np99",
                            "Kendi gerçek\np50 ms", "Acil kuyruk\nen çok", "Boşalma\nsn", "Tepe CPU\nçekirdek",
                            "Toplam CPU\nçek·sn", "Tepe CPU\nazalması\n(S2'ye göre)", "Toplam CPU\noranı"],
                     d, "T2_tepe_profili", "Tepe profili: gecikme, kuyruk, CPU (spec §7 madde 9; 3 tekrar ortalaması)", cond,
                     col_widths=[3.2, 1, 0.9, 0.9, 0.9, 0.9, 1, 0.9, 0.8, 0.9, 0.9, 1, 0.9])
        tabs.append(("T2_tepe_profili", "Tepe profili: gecikme, kuyruk, tepe/toplam CPU, S2'ye göre azalma"))

    # ---------------------------------------------------------------- geri basınç
    f = d["data"] / "step22_load_geri_basinc.csv"
    if f.exists():
        G = pd.read_csv(f)
        cond = (f"{DOCKER} · S3, 4 acil + 1 doğrulama worker'ı, CPU sınırlı (cpuset 2 / 4 çekirdek) · açık döngü profili: acil "
                "hatta tepede ≈1,10 × kapasite (adım 17 oranı) · 3 tekrar")
        fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
        labels = {"dogrulama_kapali": "doğrulama kapalı", "geri_basinc_acik": "geri basınç açık (eşik 20)",
                  "geri_basinc_kapali": "geri basınç kapalı", "esik5": "eşik 5", "esik100": "eşik 100"}
        for ax, cores in zip(axes, ("cpu2", "cpu4")):
            sub = G[G.cond.str.startswith(cores)]
            conds = [c for c in ("dogrulama_kapali", "geri_basinc_acik", "geri_basinc_kapali", "esik5", "esik100")
                     if (sub.cond == f"{cores}_{c}").any()]
            for i, c in enumerate(conds):
                r = sub[sub.cond == f"{cores}_{c}"]["tepe_ready_ms_p95"]
                ax.bar(i, r.mean(), color=[NEUTRAL, SERIES[0], SERIES[1], "#6da7ec", "#256abf"][i])
                ax.errorbar(i, r.mean(), yerr=[[r.mean() - r.min()], [r.max() - r.mean()]], fmt="none", ecolor=TEXT, capsize=3)
                ax.text(i, r.mean(), f" {tr(r.mean(), 0)}", ha="center", va="bottom", fontsize=7.5)
            ax.set_xticks(range(len(conds)))
            ax.set_xticklabels([labels[c] for c in conds], fontsize=7.5, rotation=15)
            ax.set_title(f"{cores[-1]} çekirdek", loc="left", fontsize=10)
            ax.set_ylabel("Tepede açıklama hazır p95 (ms)")
            tr_axis(ax, "y")
        p = d["figures"] / "F7_geri_basinc_cpu_sinirli.png"
        finish(fig, p, "CPU kıtken geri basınç acil hattı koruyor mu? (adım 21 notu)", cond, _src(d, "step22_load_geri_basinc.csv"))
        out.append(p)
        m = G.groupby("cond").mean(numeric_only=True).reset_index()
        rows = [[r.cond, F(r.tepe_ready_ms_p50, 1), F(r.tepe_ready_ms_p95, 1), F(r.tepe_ready_ms_p99, 1), F(r.urgent_depth_max, 0),
                 F(r.drain_after_peak_s, 1), F(r.get("verification_lag_s_p50", np.nan), 1), F(r.get("verification_lag_s_max", np.nan), 1),
                 F(r.tepe_extended_cpu_cores_peak, 2)] for _, r in m.iterrows()]
        out += table(rows, ["Koşul", "Tepe hazır\np50 ms", "Tepe hazır\np95 ms", "Tepe hazır\np99 ms", "Acil kuyruk\nen çok",
                            "Boşalma sn", "Doğrulama\ngecikmesi p50 sn", "Doğrulama\ngecikmesi en çok", "Tepe CPU"],
                     d, "T3_geri_basinc", "Geri basınç ve eşik taraması, CPU sınırlı (3 tekrar ortalaması)", cond)
        figs.append(("F7_geri_basinc_cpu_sinirli.png", "CPU sınırlı düzende geri basınç açık/kapalı, doğrulama kapalı, eşik taraması"))
        tabs.append(("T3_geri_basinc", "Geri basınç koşulları"))

    # ---------------------------------------------------------------- AOF
    f = d["data"] / "step22_load_aof.csv"
    if f.exists():
        A = pd.read_csv(f).sort_values(["cond", "rep"])
        cond = (f"{DOCKER} · S3, 6 çekirdek, tepe profili (S2 kapasitesi üstü) · her koşulda taze yığın, ISINMASIZ 3 ardışık koşum "
                "(\"ilk doğrulamalı koşum\" etkisi) · broker AOF açık ↔ kapalı")
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        for i, c in enumerate(("aof_acik", "aof_kapali")):
            sub = A[A.cond == c]
            axes[0].plot(sub.rep + 1, sub.tepe_ready_ms_p95, marker="o", color=SERIES[i], label={"aof_acik": "AOF açık (sistem)",
                                                                                                   "aof_kapali": "AOF kapalı"}[c])
            axes[1].plot(sub.rep + 1, sub.get("tepe_urgent_treeshap_ms_mean", sub.tepe_ready_ms_p50), marker="o", color=SERIES[i])
            if "aof_rewrite_in_progress_max" in sub:
                for _, r in sub.iterrows():
                    if r.aof_rewrite_in_progress_max and r.aof_rewrite_in_progress_max > 0:
                        axes[0].annotate("yeniden yazma", (r.rep + 1, r.tepe_ready_ms_p95), xytext=(4, 6),
                                         textcoords="offset points", fontsize=7, color=TEXT_2)
        axes[0].set_ylabel("Tepede açıklama hazır p95 (ms)")
        axes[1].set_ylabel("Tepede acil TreeSHAP ortalaması (ms)")
        for ax in axes:
            ax.set_xlabel("Koşum sırası (taze yığından sonra)")
            ax.set_xticks([1, 2, 3])
            tr_axis(ax, "y")
        axes[0].legend(fontsize=8)
        p = d["figures"] / "F8_aof_ilk_kosum.png"
        finish(fig, p, "\"İlk doğrulamalı koşum\" aykırılığı: Redis AOF yeniden yazma hipotezi", cond, _src(d, "step22_load_aof.csv"))
        out.append(p)
        rows = [[r.cond, int(r.rep) + 1, F(r.tepe_ready_ms_p95, 1), F(r.tepe_ready_ms_p99, 1), F(r.get("tepe_urgent_treeshap_ms_mean", np.nan), 3),
                 F(r.get("aof_rewrite_in_progress_max", np.nan), 0), F(r.get("total_forks_max", np.nan), 0), F(r.urgent_depth_max, 0)]
                for _, r in A.iterrows()]
        out += table(rows, ["Koşul", "Sıra", "Tepe hazır\np95", "Tepe hazır\np99", "Tepe TreeSHAP\nort. ms", "AOF yeniden\nyazma görüldü",
                            "Fork sayısı", "Acil kuyruk\nen çok"], d, "T4_aof", "Redis AOF hipotezi: koşum sırası × AOF", cond)
        figs.append(("F8_aof_ilk_kosum.png", "AOF açık/kapalı, koşum sırası ↔ tepe gecikmesi"))
        tabs.append(("T4_aof", "AOF koşumları ve Redis kalıcılık göstergeleri"))

    # ---------------------------------------------------------------- worker havuzu
    f = d["data"] / "step22_load_worker_havuzu.csv"
    if f.exists():
        W = pd.read_csv(f)
        cond = f"{DOCKER} · S2 (her istek acil kuyruğa), kapalı döngü 100 kullanıcı, 6 çekirdek · solo: 4 konteyner × 1 süreç; prefork: 1 konteyner × 4 süreç"
        m = W.groupby("cond").agg({c: ["mean", "min", "max"] for c in W.select_dtypes("number").columns})
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        conds = list(m.index)
        for ax, col, yl in zip(axes, ("throughput_rps", "ready_ms_p95"), ("İşlem hızı (istek/sn)", "Açıklama hazır p95 (ms)")):
            ax.bar(range(len(conds)), m[(col, "mean")], color=[SERIES[0], SERIES[1]][:len(conds)])
            ax.errorbar(range(len(conds)), m[(col, "mean")], yerr=[m[(col, "mean")] - m[(col, "min")],
                                                                   m[(col, "max")] - m[(col, "mean")]], fmt="none",
                        ecolor=TEXT, capsize=3)
            ax.set_xticks(range(len(conds)))
            ax.set_xticklabels([c.replace("S2_", "").replace("_c100", "") for c in conds])
            ax.set_ylabel(yl)
            tr_axis(ax, "y")
        p = d["figures"] / "F9_worker_havuzu.png"
        finish(fig, p, "Linux'ta prefork ↔ solo (adım 21 notu): aynı görev sayısı", cond, _src(d, "step22_load_worker_havuzu.csv"))
        out.append(p)
        rows = [[c, tr(m.loc[c, ("throughput_rps", "mean")], 0), F(m.loc[c, ("ready_ms_p50", "mean")], 2),
                 F(m.loc[c, ("ready_ms_p95", "mean")], 1), F(m.loc[c, ("urgent_treeshap_ms_mean", "mean")], 3),
                 F(m.loc[c, ("cpu_cores_mean", "mean")], 2)] for c in conds]
        out += table(rows, ["Koşul", "İstek/sn", "Hazır p50", "Hazır p95", "TreeSHAP ort. ms", "CPU çekirdek"], d,
                     "T5_worker_havuzu", "Worker havuzu: solo ↔ prefork (3 tekrar ortalaması)", cond)
        figs.append(("F9_worker_havuzu.png", "prefork ↔ solo"))
        tabs.append(("T5_worker_havuzu", "Worker havuzu"))

    # ---------------------------------------------------------------- protokol ve kalibrasyon
    f = d["data"] / "step22_load_runs.csv"
    if f.exists():
        R = pd.read_csv(f)
        R = R[R.group != "kalibrasyon"]
        g = R.groupby("group").agg(n=("valid", "size"), valid=("valid", "sum"), ext=("host_external_cpu_mean", "mean"),
                                   ext_max=("host_external_cpu_mean", "max"), late=("peak_lateness_ms", "max"),
                                   drift=("treeshap_drift", "max"), err=("n_http_errors", "sum")).reset_index()
        rows = [[r.group, int(r.n), int(r.valid), int(r.n - r.valid), F(r.ext, 1), F(r.ext_max, 1), F(r.late, 2),
                 P(r.drift) if r.drift == r.drift else "—", tr_int(int(r.err))] for _, r in g.iterrows()]
        out += table(rows, ["Grup", "Deneme", "Geçerli", "Geçersiz\n(tekrarlandı)", "VM dışı CPU\nort. %", "VM dışı CPU\nen çok %",
                            "Tepe istemci\ngecikmesi en çok ms", "TreeSHAP kayması\nen çok", "HTTP hatası"],
                     d, "T6_protokol", "Ölçüm protokolü: geçerlilik (adım 17 + adım 21 ölçütleri)",
                     "geçerlilik: VM dışı CPU ort. ≤ %18, örnek boşluğu ≤ 3 sn, açık döngüde tepe istemci gecikmesi ≤ 10 ms, "
                     "TreeSHAP ilk geçerli koşuma göre ≤ %5 yavaş; geçersiz koşum bir kez tekrarlanır · HTTP hatası: hepsi istemci "
                     "tarafında bağlantı hatası (http = −1; boşta kapanmış keep-alive bağlantısının yeniden kullanımı, D11), "
                     "isteklerin %0,03–0,4'ü, gecikme istatistiklerine girmez",
                     col_widths=[2.0, 0.9, 0.9, 1.3, 1.3, 1.3, 1.7, 1.6, 1.1])
        tabs.append(("T6_protokol", "Grup başına deneme / geçerli / geçersiz, dış CPU, istemci gecikmesi, TreeSHAP kayması"))
    if calib:
        rows = [[k, tr(v["req_per_s"], 0), tr(v["urgent_per_s"], 0), P(v["served_share"])] for k, v in calib["measured"].items()]
        out += table(rows, ["Ölçüm (sistem_çekirdek)", "İstek/sn", "Acil iş/sn", "Ön açıklama payı"], d, "T7_kalibrasyon",
                     "Açık döngü profillerinin kalibrasyonu (kapalı döngü, 200 kullanıcı, 25 sn)",
                     "durgun = 0,2·C_acil; tepe altı = 0,7·C_acil; tepe üstü = 1,3·C_acil (API tavanının %80'i sınır); geri basınç: "
                     "acil hatta 1,10 × kapasite (verilenKararlarAdim22 D4)")
        tabs.append(("T7_kalibrasyon", "Kalibrasyon ölçümleri ve profil kuralı"))
    if out:
        _readme(d, "Adım 22 — Sistem düzeyi karşılaştırma (Docker): S1 / S2 / S3 ve sistem bileşenleri",
                "Kararlar K27 #5–#7 (Docker Compose, kapalı döngü + tepe profili, aynı 6 çekirdek) ve verilenKararlarAdim22. "
                "Üretim: `benchmark.system_compare calibrate|run`, özet `benchmark.system_summary`, görseller "
                "`benchmark.generate_reports step22`. Ham veri `data/raw/<grup>/<koşul>/<tekrar>/` (requests.csv.gz: her istek; "
                "snapshots.csv: 0,5 sn'de bir kuyruklar ve Redis; docker_stats.csv: konteyner CPU/RAM; host_cpu.csv; run.json).",
                figs, tabs,
                [("step22_load_kapali_dongu.csv", "Kapalı döngü: sistem × kullanıcı × tekrar özeti"),
                 ("step22_load_tepe_profili.csv", "Tepe profili (ana kollar): aşama başına gecikme, CPU, kuyruk"),
                 ("step22_load_tepe_profili_api4.csv", "Tepe profili, API 4 süreçli S2/S3 (D10)"),
                 ("step22_load_geri_basinc.csv", "Geri basınç ve eşik taraması, CPU sınırlı"),
                 ("step22_load_aof.csv", "Redis AOF açık ↔ kapalı, koşum sırası"),
                 ("step22_load_worker_havuzu.csv", "prefork ↔ solo"),
                 ("step22_load_kalibrasyon.csv", "Kalibrasyon koşumlarının özeti"),
                 ("step22_load_timeseries.csv.gz", "Açık döngü koşumlarının saniyelik zaman serisi"),
                 ("step22_load_runs.csv", "Bütün denemeler ve geçerlilik ölçütleri"),
                 ("step22_calibration.json", "Kalibrasyon ve profiller"), ("raw/", "Ham koşum verisi")])
    return out
