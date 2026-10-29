"""Adım 23 / K30 — yük taraması, tepe-vadi ve dayanıklılık: rapor görselleri ve tabloları.

Yalnızca results/step23_uctan_uca/{data,tarama/data,tepe_vadi/data,dayaniklilik/data} altındaki kayıtlı veriden üretir
(K19). Veri üretimi: benchmark.e2e_load (ham koşumlar, git dışı) → benchmark.k30_summary (özetler).
"""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import NEUTRAL, SERIES, finish, plt, step_dirs, table, tr, tr_axis, tr_int
from benchmark.reports_step22 import DOCKER, P, _readme, _src

STEP = "step23_uctan_uca"
ORDER = ["S3api4", "S2api4", "S1"]
COLOR = {"S3api4": SERIES[0], "S2api4": NEUTRAL, "S1": SERIES[1]}
LABEL = {"S3api4": "S3 Fast-XAI", "S2api4": "S2 asenkron önbelleksiz", "S1": "S1 senkron saf TreeSHAP"}
PROF = {"s1_alti": "S1 kapasitesinin altında tepe", "s1_ustu": "S1 kapasitesinin üstünde tepe"}


def I(v):
    return "—" if v is None or (isinstance(v, float) and not np.isfinite(v)) else tr_int(int(round(v)))


def F(v, d=1):
    if d == 0:
        return I(v)                                      # tamsayıda binlik ayırıcı
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else tr(v, d)


def _plan():
    f = step_dirs(STEP)["data"] / "step23_k30_plan.json"
    return json.loads(f.read_text()) if f.exists() else None


def _cond(pl, extra=""):
    procs = pl["client"]["procs"] if pl else 2
    return (f"{DOCKER} · sistem cpuset 0–5, istemci ayrı konteyner cpuset 6–7 ({procs} süreç) · S3/S2 API 4 süreç, S1 5 · "
            f"sonuç TTL'i 20 dk, broker 512 MB · mutlak hızlar üç sisteme aynı (K30 #1) · istek zaman aşımı 60 sn"
            + (f" · {extra}" if extra else ""))


def plateau_curve(p, t):
    pre, w, post = p["cycle"]
    L, ramp = pre + w + post, p["ramp"]
    u = np.mod(t, L)
    f = np.zeros_like(t, dtype=float)
    v = u - pre
    m = (u >= pre) & (u < pre + w)
    f[m] = 1.0
    up = m & (v < ramp)
    f[up] = 0.5 * (1 - np.cos(np.pi * v[up] / ramp))
    dn = m & (v > w - ramp)
    f[dn] = 0.5 * (1 - np.cos(np.pi * (w - v[dn]) / ramp))
    return p["low"] + (p["peak"] - p["low"]) * f


# ======================================================================== kök: kalibrasyon, plan, profiller, denemeler
def root() -> list:
    d = step_dirs(STEP)
    pl = _plan()
    out = []
    if pl:
        C = pl["C"]
        fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), gridspec_kw={"width_ratios": [1, 1.6]})
        ax = axes[0]
        t = np.arange(0, sum(pl["short_profiles"]["s1_ustu"]["cycle"]), 1.0)
        for name, col in (("s1_alti", SERIES[2]), ("s1_ustu", SERIES[0])):
            ax.plot(t / 60, plateau_curve(pl["short_profiles"][name], t), color=col, label=PROF[name])
        for s, ls in (("S1", ":"), ("S2api4", "--"), ("S3api4", "-.")):
            ax.axhline(C[s], color=COLOR[s] if s != "S3api4" else NEUTRAL, lw=0.8, ls=ls)
            ax.text(0.2, C[s], f"C {LABEL[s].split()[0]} {tr_int(round(C[s]))}", fontsize=7, ha="left",
                    va="bottom", color=TEXT2)
        ax.set_title("Tepe-vadi (10 dk, 3 tekrar)", loc="left", fontsize=10)
        ax.set_xlabel("Zaman (dk)")
        ax.set_ylabel("Gönderim hızı (istek/sn)")
        ax.legend(fontsize=7, loc="center right")
        ax.set_ylim(0, max(C.values()) * 1.12)
        ax = axes[1]
        e = pl["endurance_profile"]
        t = np.arange(0, e["n_cycles"] * sum(e["cycle"]), 1.0)
        ax.plot(t / 60, plateau_curve(e, t), color=SERIES[0])
        ax.axhline(C["S1"], color=COLOR["S1"], lw=0.8, ls=":")
        ax.set_title(f"Dayanıklılık ({tr_int(e['n_cycles'])} × {tr_int(sum(e['cycle']) // 60)} dk)", loc="left",
                     fontsize=10)
        ax.set_xlabel("Zaman (dk)")
        p = d["figures"] / "F1_yuk_profilleri.png"
        finish(fig, p, "K30 yük profilleri: mutlak hızlar, üç sisteme aynen",
               f"{DOCKER} · durgun {tr_int(pl['short_profiles']['s1_ustu']['low'])}/sn, tepeler "
               f"{tr_int(pl['peaks']['s1_alti'])} ve {tr_int(pl['peaks']['s1_ustu'])}/sn; düz tepe "
               f"{tr_int(pl['plateau_s'])} sn (dayanıklılık {tr_int(pl['plateau_endurance_s'])} sn), broker bellek bütçesi "
               f"{tr_int(pl['budget_records'])} kayıt · noktalı çizgiler: kalibrasyonla ölçülen kapasiteler",
               _src(d, "step23_k30_plan.json"))
        out.append(p)
        rows = [["C1 (S1 kapasitesi)", F(C["S1"], 0)], ["C2 (S2 kapasitesi)", F(C["S2api4"], 0)],
                ["C3 (S3 kapasitesi)", F(C["S3api4"], 0)],
                ["İstemci tavanı", f"{F(pl['client']['ceiling'], 0)} ({pl['client']['procs']} süreç)"],
                ["Tarama adımları", ", ".join(tr_int(x) for x in pl["sweep"]["levels"])],
                ["Adım süresi", f"{tr_int(pl['sweep']['level_s'])} sn (ilk {tr_int(pl['sweep']['warmup_s'])} sn ısınma)"],
                ["Tepeler", f"S1 altı {tr_int(pl['peaks']['s1_alti'])}, S1 üstü {tr_int(pl['peaks']['s1_ustu'])}"],
                ["Durgun hız", tr_int(pl["short_profiles"]["s1_ustu"]["low"])],
                ["Düz tepe", f"{tr_int(pl['plateau_s'])} sn (dayanıklılık {tr_int(pl['plateau_endurance_s'])} sn)"],
                ["Kırılma ölçütü", f"işlenen ≥ %{tr(100 * pl['breakpoint']['processed_share'], 0)}, hazır p95 ≤ "
                                   f"{tr_int(int(pl['breakpoint']['ready_p95_ms']))} ms"],
                ["Plan yazıldı", pl["written_at"]]]
        out += table(rows, ["", "Değer (istek/sn)"], d, "T1_kalibrasyon_plan",
                     "K30 kalibrasyonu ve plan (karşılaştırma ölçümünden önce kayda geçti)",
                     "C: kapalı döngü (200 kullanıcı, 25 sn), 3 tekrar, geçerlilerin ortancası. C'ler yalnızca ızgara ve "
                     "rapor için; yük üç sisteme aynı mutlak hızlarla (K30 #1).", col_widths=[3.4, 9.0])
    f = d["data"] / "step23_k30_runs.csv"
    if f.exists():
        R = pd.read_csv(f)
        R = R[~R["group"].isin(["duman", "duman_tepe"])]                 # kod sınamaları, ölçüm değil (D16)
        g = R.groupby(["group", "system"], dropna=False).agg(
            n=("valid", "size"), valid=("valid", lambda s: int((s == True).sum())),  # noqa: E712
            errors=("n_http_errors", "sum"), timeouts=("n_timeouts", "sum"),
            ext=("host_external_cpu_mean", "mean"), bad=("bad_window_share", "max")).reset_index()
        rows = [[r.group, LABEL.get(r.system, r.system if isinstance(r.system, str) else "—"), tr_int(r.n),
                 tr_int(r.valid), tr_int(int(r.errors)) if pd.notna(r.errors) else "—",
                 tr_int(int(r.timeouts)) if pd.notna(r.timeouts) else "—", F(r.ext), P(r.bad)] for r in g.itertuples()]
        out += table(rows, ["Grup", "Sistem", "Deneme", "Geçerli", "HTTP hata", "Zaman\naşımı", "Dış CPU\n% ort.",
                            "Geçersiz pencere\nen çok"], d, "T2_protokol",
                     "K30 denemeleri (geçersizler dahil, hiçbiri silinmedi)",
                     "Geçersiz pencere: 30 sn'de VM dışı CPU > %18 ya da istemci gecikmesi > 10 ms; pay > %10 ise deneme "
                     "bir kez yeniden. Ayrıntı: data/step23_k30_runs.csv.",
                     col_widths=[1.8, 3.2, 1.0, 1.0, 1.1, 1.0, 1.0, 1.4])
    return out


TEXT2 = "#52514e"


# ======================================================================== yük taraması
def _band(ax, L, s, col, ycol, **kw):
    g = L[L.system == s].groupby("rate")[ycol]
    med = g.median()
    ax.plot(med.index, med.values, marker="o", ms=3.5, color=COLOR[s], label=LABEL[s], **kw)
    ax.fill_between(med.index, g.min().values, g.max().values, color=COLOR[s], alpha=0.15, lw=0)
    bad = L[(L.system == s) & (~L["valid"].astype(bool))].groupby("rate")[ycol].median()   # D15: geçersiz adım
    if len(bad):
        ax.scatter(bad.index, bad.values, s=46, facecolors="white", edgecolors=COLOR[s], zorder=3, lw=1.2)


def tarama() -> list:
    d = step_dirs(f"{STEP}/tarama")
    f = d["data"] / "step23_sweep_levels.csv"
    if not f.exists():
        return []
    pl = _plan()
    L = pd.read_csv(f)
    B = pd.read_csv(d["data"] / "step23_sweep_breakpoints.csv")
    systems = [s for s in ORDER if s in set(L.system)]
    nrep = L.groupby("system")["rep"].nunique().min()
    cond = _cond(pl, f"adım başına {tr_int(pl['sweep']['level_s'])} sn (ilk {tr_int(pl['sweep']['warmup_s'])} sn ısınma), "
                     f"{nrep} tekrar (sıra dönüşümlü); çizgi ortanca, gölge en az–en çok" if pl else "")
    L = L.assign(ready_p95_plot=L["ready_p95_all_ms"].replace(np.inf, np.nan).fillna(6e4).clip(upper=6e4))
    out = []
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), sharex=True)
    for s in systems:
        _band(axes[0], L, s, COLOR[s], "first_p95")
        _band(axes[1], L, s, COLOR[s], "ready_p95_plot")
    axes[0].set_title("İlk yanıt p95", loc="left", fontsize=10)
    axes[1].set_title("Açıklamanın hazır olması p95 (işlenmeyen = sonsuz, 60 sn'de kesildi)", loc="left", fontsize=10)
    for ax in axes:
        ax.set_yscale("log")
        ax.set_xlabel("Gönderim hızı (istek/sn)")
    axes[0].set_ylabel("ms (log)")
    if pl:
        axes[1].axhline(pl["breakpoint"]["ready_p95_ms"], color=NEUTRAL, ls="--", lw=0.8)
        axes[1].text(L.rate.min(), pl["breakpoint"]["ready_p95_ms"] * 1.1, "kırılma ölçütü", fontsize=7, color=TEXT2)
    axes[0].scatter([], [], s=46, facecolors="white", edgecolors=NEUTRAL, label="geçersiz adım (D15; istemci gecikmesi)")
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F1_gecikme_yuk.png"
    finish(fig, p, "Gecikme–yük eğrisi: hangi hızda hangi sistem kırılıyor?", cond, _src(d, "step23_sweep_levels.csv"))
    out.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2), sharex=True)
    for s in systems:
        _band(axes[0], L, s, COLOR[s], "ready_per_s")
        _band(axes[1], L, s, COLOR[s], "processed_share")
    lim = [L.rate.min(), L.rate.max()]
    axes[0].plot(lim, lim, color=NEUTRAL, lw=0.8, ls=":", label="gönderilen = hazır")
    axes[0].set_title("Açıklaması hazır olan istek / sn (ölçüm penceresinde)", loc="left", fontsize=10)
    axes[1].set_title("İşlenen pay (HTTP 200 ve açıklama hazır)", loc="left", fontsize=10)
    if pl:
        axes[1].axhline(pl["breakpoint"]["processed_share"], color=NEUTRAL, ls="--", lw=0.8)
    tr_axis(axes[1], "y", 0)
    for ax in axes:
        ax.set_xlabel("Gönderim hızı (istek/sn)")
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F2_islem_hizi.png"
    finish(fig, p, "İş hızı: gönderilen yükün ne kadarı işleniyor?", cond, _src(d, "step23_sweep_levels.csv"))
    out.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), sharex=True)
    for s in systems:
        _band(axes[0], L, s, COLOR[s], "cpu_ms_per_request")
        _band(axes[1], L, s, COLOR[s], "cpu_cores_mean")
    axes[0].set_title("İşlenen istek başına CPU (ms, bütün konteynerler)", loc="left", fontsize=10)
    axes[1].set_title("Ortalama CPU (çekirdek; sistemin payı 6)", loc="left", fontsize=10)
    axes[1].axhline(6, color=NEUTRAL, ls=":", lw=0.8)
    for ax in axes:
        ax.set_xlabel("Gönderim hızı (istek/sn)")
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F3_cpu.png"
    finish(fig, p, "CPU maliyeti: önbellek işi azaltıyor mu, yalnızca zamanda mı kaydırıyor?",
           cond + " · S3'te doğrulama (oran 1,0) ölçüm penceresinde tamamlanmayabilir: geri kalanı boşalma sırasında",
           _src(d, "step23_sweep_levels.csv"))
    out.append(p)
    if "S3api4" in systems:
        S3 = L[(L.system == "S3api4") & L["valid"].astype(bool)].groupby("rate")   # yalnızca geçerli adımlar (D15)
        fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), sharex=True)
        for col, lab, c in (("own_p50", "p50", SERIES[0]), ("own_p95", "p95", SERIES[1])):
            axes[0].plot(S3[col].median().index, S3[col].median().values / 1e3, marker="o", ms=3.5, color=c, label=lab)
        axes[0].set_title("S3: kendi açıklamasının hazır olması (doğrulama, sn)", loc="left", fontsize=10)
        axes[0].legend(fontsize=8)
        axes[1].plot(S3["pending_verify_max"].median().index, S3["pending_verify_max"].median().values, marker="o",
                     ms=3.5, color=SERIES[0], label="bekleyen doğrulama, en çok")
        axes[1].set_title("S3: bekleyen doğrulamalar (en çok)", loc="left", fontsize=10)
        tr_axis(axes[1], "y", 0)
        for ax in axes:
            ax.set_xlabel("Gönderim hızı (istek/sn)")
        p = d["figures"] / "F4_s3_dogrulama.png"
        finish(fig, p, "S3'ün ödediği bedel: doğrulama gecikiyor", cond + " · sevkiyat tavanı 200/sn (K21) · yalnızca geçerli adımlar",
               _src(d, "step23_sweep_levels.csv"))
        out.append(p)
    bm = B[B.rep == "ortanca"].set_index("system")
    br = B[B.rep != "ortanca"]
    rows = []
    for s in systems:
        reps = br[br.system == s].sort_values("rep")
        rows.append([LABEL[s], I(bm.loc[s, "sustained_rate"]) if s in bm.index else "—",
                     " / ".join(I(v) for v in reps["sustained_rate"]),
                     " / ".join(I(v) + (" (geçersiz)" if str(fv) == "False" else "")
                                for v, fv in zip(reps["first_failing_rate"], reps["first_failing_valid"])),
                     I(bm.loc[s, "max_ready_per_s"]) if s in bm.index else "—",
                     I(pl["C"][s]) if pl else "—"])
    out += table(rows, ["Sistem", "Dayanılan hız\n(ortanca)", "Tekrar başına", "İlk kırılan\nadım", "En yüksek\nhazır/sn",
                        "Kapalı döngü\nC"], d, "T1_kirilma", "Kırılma noktaları (dayanılan en yüksek adım)",
                 f"Dayanılan: işlenen ≥ %{tr(100 * pl['breakpoint']['processed_share'], 0)} ve hazır p95 ≤ "
                 f"{tr_int(int(pl['breakpoint']['ready_p95_ms']))} ms, altındaki bütün adımlar da sağlıyor. — = en düşük adım "
                 "da sağlamıyor / hiçbiri kırılmadı." if pl else None,
                 col_widths=[3.2, 1.6, 2.4, 2.4, 1.6, 1.6])
    M = L.groupby(["system", "rate"]).median(numeric_only=True).reset_index()
    rows = [[LABEL[r.system], tr_int(r.rate), F(r.sent_per_s, 0), F(r.ready_per_s, 0), P(r.processed_share),
             F(r.first_p50), F(r.first_p95), F(r.ready_p95_all_ms, 0) if np.isfinite(r.ready_p95_all_ms) else "∞",
             P(r.served_share), F(r.cpu_ms_per_request, 2), F(r.cpu_cores_mean, 2),
             tr_int(int(L[(L.system == r.system) & (L.rate == r.rate)]["n_http_errors"].sum())),
             f"{int(L[(L.system == r.system) & (L.rate == r.rate)]['valid'].astype(bool).sum())}/"
             f"{int(((L.system == r.system) & (L.rate == r.rate)).sum())}"]
            for s in systems for r in M[M.system == s].itertuples()]
    out += table(rows, ["Sistem", "Adım", "Gönderilen\n/sn", "Hazır\n/sn", "İşlenen", "İlk yanıt\np50 ms",
                        "İlk yanıt\np95 ms", "Hazır\np95 ms", "Sunulan", "CPU ms\n/istek", "CPU\nçekirdek",
                        "Hata\n(toplam)", "Geçerli\ntekrar"], d, "T2_adimlar",
                 "Yük taraması: adım başına (tekrarların ortancası)",
                 "Hata: HTTP 200 dışı (zaman aşımı dahil), bütün tekrarların toplamı. Geçerli tekrar: protokolü geçen / "
                 "tekrar; geçersiz tekrarın sayıları ortancaya girer ama yalnızca betimleyicidir (D15).",
                 col_widths=[2.6, 0.8, 1.0, 0.9, 0.9, 1.0, 1.0, 1.0, 0.9, 0.9, 0.9, 0.9, 0.9])
    _readme(d, "Adım 23 / K30 — Yük taraması (gecikme–yük eğrileri, kırılma noktaları)",
            "Sabit hızlı adımlar; her adım aynı mutlak hızla üç sisteme, aynı gövdelerle, sıra tekrar başına dönüşümlü. "
            "Adımlar arasında kuyruklar boşaltılır, sonuç kayıtları temizlenir, boşta kapısı beklenir.",
            [("F1_gecikme_yuk.png", "İlk yanıt p95 ve açıklamanın hazır olması p95, gönderim hızına göre"),
             ("F2_islem_hizi.png", "Hazır olan istek/sn ve işlenen pay"), ("F3_cpu.png", "İstek başına CPU ve ortalama çekirdek"),
             ("F4_s3_dogrulama.png", "S3: doğrulama gecikmesi ve bekleyen doğrulamalar")],
            [("T1_kirilma", "Dayanılan en yüksek hız"), ("T2_adimlar", "Adım başına bütün ölçütler")],
            [("step23_sweep_levels.csv", "Sistem × tekrar × adım"), ("step23_sweep_breakpoints.csv", "Kırılma noktaları"),
             ("step23_sweep_seconds.csv.gz", "Saniyelik: gönderim, gecikme, kuyruklar, CPU")])
    return out


# ======================================================================== döngülü profiller
def _series(SEC, s, col, roll=5):
    g = SEC[SEC.system == s].groupby("sec")[col].median()
    return g.rolling(roll, min_periods=1, center=True).median()


def tepe_vadi() -> list:
    d = step_dirs(f"{STEP}/tepe_vadi")
    f = d["data"] / "step23_tepe_vadi_summary.csv"
    if not f.exists():
        return []
    pl = _plan()
    SM = pd.read_csv(f)
    SEC = pd.read_csv(d["data"] / "step23_tepe_vadi_seconds.csv.gz")
    RC = pd.read_csv(d["data"] / "step23_tepe_vadi_recovery.csv")
    nrep = SM.groupby(["profile", "system"]).size().min()
    cond = _cond(pl, f"{nrep} tekrar (sıra dönüşümlü); çizgi: tekrarların saniyelik ortancası, 5 sn kayan ortanca")
    out = []
    names = [n for n in ("s1_alti", "s1_ustu") if n in set(SM.profile)]
    for k, name in enumerate(names, 1):
        S = SEC[SEC.profile == name]
        systems = [s for s in ORDER if s in set(S.system)]
        fig, axes = plt.subplots(3, 1, figsize=(12.5, 8.4), sharex=True)
        for s in systems:
            axes[0].plot(_series(S, s, "sent").index / 60, _series(S, s, "sent"), color=COLOR[s], lw=1, label=LABEL[s])
            axes[1].plot(_series(S, s, "first_p95").index / 60, _series(S, s, "first_p95"), color=COLOR[s], lw=1)
            axes[2].plot(_series(S, s, "ready_p95").index / 60, _series(S, s, "ready_p95"), color=COLOR[s], lw=1)
        axes[0].set_ylabel("Gönderilen /sn")
        axes[1].set_ylabel("İlk yanıt p95 (ms)")
        axes[2].set_ylabel("Hazır p95 (ms)")
        for ax in axes[1:]:
            ax.set_yscale("log")
        axes[2].set_xlabel("Zaman (dk)")
        axes[0].legend(fontsize=8, loc="upper right")
        p = d["figures"] / f"F{k}_{name}.png"
        finish(fig, p, f"Tepe-vadi: {PROF[name]} ({tr_int(pl['peaks'][name]) if pl else ''}/sn)", cond,
               _src(d, "step23_tepe_vadi_seconds.csv.gz"))
        out.append(p)
    fig, axes = plt.subplots(1, len(names), figsize=(12.5, 4.0), sharey=True, squeeze=False)
    for ax, name in zip(axes[0], names):
        S = SEC[SEC.profile == name]
        for s in [s for s in ORDER if s in set(S.system)]:
            for col, ls in (("urgent_depth", "-"), ("pending_verify", "--")):
                if col in S and S.loc[S.system == s, col].notna().any():
                    ser = _series(S, s, col)
                    ax.plot(ser.index / 60, ser, color=COLOR[s], ls=ls, lw=1,
                            label=f"{LABEL[s]}: {'acil kuyruk' if col == 'urgent_depth' else 'bekleyen doğrulama'}")
        ax.set_title(PROF[name], loc="left", fontsize=10)
        ax.set_xlabel("Zaman (dk)")
        tr_axis(ax, "y", 0)
    axes[0][0].set_ylabel("İş sayısı")
    axes[0][0].legend(fontsize=7)
    p = d["figures"] / f"F{len(names) + 1}_kuyruklar.png"
    finish(fig, p, "Tepede biriken iş ve boşalma", cond, _src(d, "step23_tepe_vadi_seconds.csv.gz"))
    out.append(p)
    rows = []
    for name in names:
        for s in [s for s in ORDER if s in set(SM.system)]:
            g = SM[(SM.profile == name) & (SM.system == s)]
            r = RC[(RC.profile == name) & (RC.system == s)]
            if not len(g):
                continue
            rows.append([PROF[name], LABEL[s], tr_int(len(g)), F(g.first_peak_p50.median(), 2),
                         F(g.first_peak_p99.median(), 0), F(g.ready_peak_p95.median(), 0), F(g.ready_peak_p99.median(), 0),
                         F(g.own_peak_p95.median() / 1e3) if "own_peak_p95" in g else "—",
                         tr_int(int(g.n_http_errors.sum())), tr_int(int(g.n_timeouts.sum())),
                         F(r.urgent_recovery_s.median(), 0) if "urgent_recovery_s" in r else "—",
                         F(r.verify_recovery_s.median(), 0) if "verify_recovery_s" in r and r.verify_recovery_s.notna().any()
                         else "—", F(g.cpu_peak_cores_30s.median(), 2)])
    out += table(rows, ["Profil", "Sistem", "Tekrar", "Tepe ilk\nyanıt p50", "Tepe ilk\nyanıt p99", "Tepe hazır\np95 ms",
                        "Tepe hazır\np99 ms", "Tepe kendi\np95 sn", "Hata", "Zaman\naşımı", "Acil kuyruk\nboşalma sn",
                        "Doğrulama\nboşalma sn", "Tepe CPU\nçekirdek"], d, "T1_tepe_vadi",
                 "Tepe-vadi: tepe dönemi ve sonrası (tekrarların ortancası; hata / zaman aşımı toplam)",
                 "Boşalma: tepenin bitişinden kuyruğun tepe öncesi düzeyine (+5) dönmesine kadar. Tepe CPU: 30 sn kayan "
                 "ortalamanın en büyüğü.", col_widths=[2.6, 2.6, 0.8, 1.0, 1.0, 1.1, 1.1, 1.1, 0.8, 0.9, 1.2, 1.2, 1.1])
    _readme(d, "Adım 23 / K30 — Tepe-vadi (S1'in kapasitesinin altında ve üstünde tepe)",
            "10 dakikalık profil: durgun → kosinüs yükseliş → düz tepe → kosinüs iniş → durgun; her sistem taze yığınla, "
            "3 tekrar, sıra dönüşümlü.",
            [(f"F{k}_{n}.png", f"{PROF[n]}: gönderim, ilk yanıt p95, hazır p95") for k, n in enumerate(names, 1)] +
            [(f"F{len(names) + 1}_kuyruklar.png", "Acil kuyruk ve bekleyen doğrulamalar")],
            [("T1_tepe_vadi", "Tepe dönemi ölçütleri ve boşalma süreleri")],
            [("step23_tepe_vadi_summary.csv", "Koşum özetleri"), ("step23_tepe_vadi_recovery.csv", "Tepe sonrası boşalma"),
             ("step23_tepe_vadi_cycles.csv", "Aşama başına ölçütler"),
             ("step23_tepe_vadi_seconds.csv.gz", "Saniyelik zaman serisi")])
    return out


def dayaniklilik() -> list:
    d = step_dirs(f"{STEP}/dayaniklilik")
    f = d["data"] / "step23_dayaniklilik_summary.csv"
    if not f.exists():
        return []
    pl = _plan()
    SM = pd.read_csv(f).set_index("system")
    SEC = pd.read_csv(d["data"] / "step23_dayaniklilik_seconds.csv.gz")
    CY = pd.read_csv(d["data"] / "step23_dayaniklilik_cycles.csv")
    systems = [s for s in ORDER if s in SM.index]
    e = pl["endurance_profile"] if pl else None
    cond = _cond(pl, f"{tr_int(e['n_cycles'])} × {tr_int(sum(e['cycle']) // 60)} dk, tepe {tr_int(e['peak'])}/sn, "
                     f"durgun {tr_int(e['low'])}/sn; sistem başına 1 koşum" if e else "")
    out = []
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0))
    for s in systems:
        c = CY[(CY.system == s) & (CY.phase == "tepe")].sort_values("cycle")
        axes[0].plot(c.cycle + 1, c.first_p99, marker="o", color=COLOR[s], label=LABEL[s])
        axes[1].plot(c.cycle + 1, c.ready_p99, marker="o", color=COLOR[s], label=LABEL[s])
    axes[0].set_title("Tepede ilk yanıt p99 (ms)", loc="left", fontsize=10)
    axes[1].set_title("Tepede açıklamanın hazır olması p99 (ms)", loc="left", fontsize=10)
    for ax in axes:
        ax.set_yscale("log")
        ax.set_xlabel("Döngü")
        ax.set_xticks(range(1, int(CY.cycle.max()) + 2))
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F1_dongu_tepeleri.png"
    finish(fig, p, "Dayanıklılık: tepeler döngüden döngüye kötüleşiyor mu?", cond, _src(d, "step23_dayaniklilik_cycles.csv"))
    out.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), sharex=True)
    for s in systems:
        S = SEC[SEC.system == s]
        if "mem_total" in S:
            axes[0].plot(S.sec / 60, S.mem_total, color=COLOR[s], lw=0.8, label=LABEL[s])
        if "mem_api" in S:
            axes[1].plot(S.sec / 60, S.mem_api, color=COLOR[s], lw=0.8, label=LABEL[s])
    axes[0].set_title("Bütün konteynerlerin belleği (MB)", loc="left", fontsize=10)
    axes[1].set_title("API belleği (MB)", loc="left", fontsize=10)
    for ax in axes:
        ax.set_xlabel("Zaman (dk)")
        tr_axis(ax, "y", 0)
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F2_bellek.png"
    finish(fig, p, "Dayanıklılık: bellek sızıntısı var mı?", cond + " · eğim tabloda (1. döngüden sonra)",
           _src(d, "step23_dayaniklilik_seconds.csv.gz"))
    out.append(p)
    rows = []
    for s in systems:
        r = SM.loc[s]
        rows.append([LABEL[s], tr_int(int(r.n_requests)), tr_int(int(r.n_http_errors)), tr_int(int(r.n_timeouts)),
                     F(r.first_p50, 2), F(r.first_peak_p99, 0), F(r.ready_peak_p99, 0),
                     F(r.verify_delay_s_p95) if pd.notna(r.verify_delay_s_p95) else "—",
                     F(r.cpu_ms_per_request, 2), F(r.mem_total_max, 0),
                     F(r.get("mem_api_slope_mb_per_h", np.nan)), F(r.get("peak_first_p99_slope_per_cycle", np.nan), 2),
                     "evet" if r.valid else "hayır"])
    out += table(rows, ["Sistem", "İstek", "Hata", "Zaman\naşımı", "İlk yanıt\np50 ms", "Tepe ilk\nyanıt p99",
                        "Tepe hazır\np99 ms", "Doğrulama\np95 sn", "CPU ms\n/istek", "Bellek en\nçok MB",
                        "API bellek\nMB/sa", "Tepe p99\neğimi/döngü", "Geçerli"], d, "T1_dayaniklilik",
                 "Dayanıklılık özeti (S1 üstü tepe, 4 döngü)",
                 "Bellek eğimi: 1. döngüden sonra doğrusal uydurma. Tepe p99 eğimi: döngü başına ms.",
                 col_widths=[2.6, 1.1, 0.8, 0.9, 1.0, 1.0, 1.1, 1.1, 0.9, 1.1, 1.1, 1.1, 0.9])
    f = step_dirs(STEP)["data"] / "step23_k30_stall_scan.csv"
    if f.exists():
        T = pd.read_csv(f)
        rows = [[r.path, tr_int(int(r.n_requests)), tr_int(int(r.n_http_errors)), tr_int(int(r.windows_p95_over_100ms)),
                 tr_int(int(r.windows_p95_over_1s)), F(r.worst_window_p95_ms, 0), F(r.max_first_ms, 0),
                 r.container_restarts if isinstance(r.container_restarts, str) and r.container_restarts else "yok"]
                for r in T.itertuples()]
        out += table(rows, ["Koşum", "İstek", "Hata", "10 sn pencere\np95 > 100 ms", "p95 > 1 sn", "En kötü\npencere ms",
                            "En uzun\nistek ms", "Yeniden\nbaşlama"], d, "T2_takilma_taramasi",
                     "Takılma taraması (tepe-vadi ve dayanıklılık koşumları; D13)",
                     "Protokol pencereleri sistemin yanıt süresine bakmaz; bu tarama yalnızca raporlanır.",
                     col_widths=[3.6, 1.1, 0.8, 1.3, 1.0, 1.1, 1.1, 1.3])
    _readme(d, "Adım 23 / K30 — Dayanıklılık (her sistem 2 saat, S1 üstü tepe)",
            "Dört döngü; her döngüde S1'in kapasitesinin üstünde düz tepe. Sızıntı (bellek eğimi) ve tepelerin döngüden "
            "döngüye kötüleşmesi aranır.",
            [("F1_dongu_tepeleri.png", "Döngü başına tepe p99 (ilk yanıt, hazır)"),
             ("F2_bellek.png", "Bellek zaman serisi (bütün konteynerler, API)")],
            [("T1_dayaniklilik", "Sistem başına özet"), ("T2_takilma_taramasi", "Takılma taraması (K30 koşumlarının hepsi)")],
            [("step23_dayaniklilik_summary.csv", "Sistem özetleri"), ("step23_dayaniklilik_cycles.csv", "Döngü × aşama"),
             ("step23_dayaniklilik_seconds.csv.gz", "Saniyelik zaman serisi"),
             ("step23_dayaniklilik_windows30.csv", "30 sn anlık görüntüler (spec §7.3)"),
             ("step23_dayaniklilik_recovery.csv", "Tepe sonrası boşalma"),
             ("step23_dayaniklilik_requests_sample.csv.gz", "%5 istek örneklemi")])
    return out


def k30() -> list:
    return root() + tarama() + tepe_vadi() + dayaniklilik()
