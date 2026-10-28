"""Adım 23 — uçtan uca uzun koşum ve sınıra-yakınlık önceliği: rapor görselleri ve tabloları.

Yalnızca results/step23_uctan_uca/{data,e2e/data,oncelik/data,bellek/data} altındaki kayıtlı veriden üretir (K19).
Veri üretimi: benchmark.e2e_compare (ham koşumlar, git dışı) → benchmark.e2e_summary (özetler).
"""
import json

import numpy as np
import pandas as pd

from benchmark.report_style import NEUTRAL, SERIES, TEXT_2, finish, plt, step_dirs, table, tr, tr_axis, tr_int
from benchmark.reports_step22 import DOCKER, P, _readme, _src

STEP = "step23_uctan_uca"
ORDER = ["S3api4", "S2api4", "S1"]
COLOR = {"S3api4": SERIES[0], "S2api4": NEUTRAL, "S1": SERIES[1]}
LABEL = {"S3api4": "S3 Fast-XAI (API 4 süreç)", "S2api4": "S2 asenkron önbelleksiz (API 4 süreç)",
         "S1": "S1 senkron saf TreeSHAP (API 5 süreç)"}
COND0 = (f"{DOCKER} · sistem cpuset 0–5 (6 çekirdek), istemci ayrı konteyner cpuset 6–7 (2 süreç) · "
         f"sonuç TTL'i 20 dk, broker 512 MB · dedup kapalı (D3) · adım 17/21 protokolü, 30 sn pencere geçerliliği")


def F(v, d=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else tr(v, d)


def _cal(d_root):
    f = d_root["data"] / "step23_calibration.json"
    return json.loads(f.read_text()) if f.exists() else None


def _prof_text(p):
    return (f"döngü {tr_int(sum(p['cycle']) // 60)} dk × {p['n_cycles']} (durgun {tr_int(p['cycle'][0])} sn, tepe "
            f"{tr_int(p['cycle'][1])} sn, durgun {tr_int(p['cycle'][2])} sn) · durgun {tr_int(p['low'])}/sn, tepe "
            f"{tr_int(p['peak'])}/sn")


def rate_curve(p, t):
    pre, w, post = p["cycle"]
    L = pre + w + post
    u = np.mod(t, L)
    r = np.full_like(t, float(p["low"]))
    m = (u >= pre) & (u < pre + w)
    r[m] = p["low"] + (p["peak"] - p["low"]) * 0.5 * (1 - np.cos(2 * np.pi * (u[m] - pre) / w))
    return r


# ======================================================================== kök: profil, kalibrasyon, protokol
def root() -> list:
    d = step_dirs(STEP)
    out = []
    cal = _cal(d)
    if cal:
        C = cal["C"]
        k28 = {"cycle": [720, 360, 720], "n_cycles": 1, "low": round(0.15 * C), "peak": cal["e2e_profile"]["peak"]}
        ch = dict(cal["e2e_profile"], n_cycles=1)
        t = np.arange(0, 1800, 1.0)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(t / 60, rate_curve(k28, t), color=NEUTRAL, ls="--", label="K28 #1'in profili (24 dk durgun 0,15C, 6 dk tepe)")
        ax.plot(t / 60, rate_curve(ch, t), color=SERIES[0], label="uygulanan (D8: broker belleğine göre)")
        ax.axhline(C, color=SERIES[1], lw=0.9, ls=":")
        ax.text(29.7, C * 1.02, f"C = S2'nin kapasitesi ({tr_int(round(C))}/sn)", fontsize=8, color=SERIES[1], ha="right")
        ax.set_xlabel("Döngü içinde zaman (dk)")
        ax.set_ylabel("Gönderim hızı (istek/sn)")
        ax.legend(fontsize=8, loc="upper left")
        m = cal["memory"]
        p = d["figures"] / "F1_yuk_profili.png"
        finish(fig, p, "Uzun koşumun yük profili: bir döngü (2 saatte 4 döngü)",
               f"{DOCKER} · tepe 1,2C korunuyor; K28 profili 20 dk TTL ile en kötü 20 dk'da "
               f"{tr_int(m['k28_profile_worst_window_records'])} kayıt (~{tr_int(round(m['k28_profile_worst_window_records'] * m['bytes_per_request'] / 2**20))} MB)"
               f" tutardı; uygulanan {tr_int(m['worst_ttl_window_records'])} kayıt (bütçe {tr_int(round(m['budget_mb']))} MB = 512 MB × 0,8)",
               _src(d, "step23_calibration.json"))
        out.append(p)
        rows = [[k, F(v["req_per_s"], 0), P(v["served_share"]), "evet" if v["valid"] else "hayır"]
                for k, v in cal["measured"].items()]
        rows += [["Profil (uzun koşum)", _prof_text(cal["e2e_profile"]), "", ""],
                 ["Profil (öncelik ölçümü)", _prof_text(cal["priority_profile"]), "", ""],
                 ["Ortalama hız", f"{F(m['mean_rate'])}/sn", "", ""],
                 ["S1 süreç başına sonuç deposu (D9)", tr_int(cal["s1_result_store_max_items"]), "", ""]]
        out += table(rows, ["Ölçüm", "Değer (istek/sn)", "Sunulan pay", "Geçerli"], d, "T1_kalibrasyon_profil",
                     "Kalibrasyon (kapalı döngü, 200 kullanıcı, 25 sn) ve seçilen profiller",
                     "C = S2api4'ün iş hızı; tepe = min(1,2C; API tavanı × 0,8); durgun 0,05C; tepe süresi broker bellek "
                     "bütçesiyle (verilenKararlarAdim23 D8)", col_widths=[4.2, 6.5, 1.6, 1.0])
    f = d["data"] / "step23_runs.csv"
    if f.exists():
        R = pd.read_csv(f)
        R = R[~R["group"].isin(["duman"])]
        rows = [[r.group, r.cond, r.run, "evet" if r.valid else "hayır", tr_int(int(r.n_requests)) if pd.notna(r.n_requests) else "—",
                 tr_int(int(r.n_http_errors)) if "n_http_errors" in R and pd.notna(r.n_http_errors) else "—",
                 tr_int(int(r.n_retried)) if "n_retried" in R and pd.notna(r.n_retried) else "—",
                 P(r.bad_window_share) if "bad_window_share" in R and pd.notna(r.bad_window_share) else "—",
                 F(r.host_external_cpu_mean)] for r in R.itertuples()]
        out += table(rows, ["Grup", "Koşul", "Deneme", "Geçerli", "İstek", "HTTP hata", "Yeniden\ndeneme",
                            "Geçersiz\npencere", "Dış CPU\n% ort."], d, "T2_protokol",
                     "Bütün denemeler (geçersizler dahil, hiçbiri silinmedi)",
                     "Geçersiz pencere: 30 sn'de VM dışı CPU > %18 ya da istemci gecikmesi > 10 ms; pay > %10 ise koşum "
                     "bir kez yeniden (K28 #2). Kalibrasyon: adım 22 kuralı (koşum ortalaması).",
                     col_widths=[1.6, 2.4, 1.2, 0.9, 1.2, 1.0, 1.0, 1.0, 1.0])
    return out


# ======================================================================== bellek ölçümü (D8)
def bellek() -> list:
    d = step_dirs(f"{STEP}/bellek")
    f = d["data"] / "step23_memory_probe.csv"
    if not f.exists():
        return []
    S = pd.read_csv(f)
    meta = json.loads((d["data"] / "step23_memory_probe.json").read_text())
    m = meta.get("memory") or {}
    out = []
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
    ax = axes[0]
    ax.plot(S["requests_cum"] / 1e3, S["broker_used_mb"], color=SERIES[0], label="broker used_memory")
    ax.plot(S["requests_cum"] / 1e3, S["broker_rss_mb"], color=SERIES[0], ls="--", lw=1, label="broker RSS")
    ax.set_xlabel("Gönderilen istek (bin)")
    ax.set_ylabel("Broker Redis belleği (MB)")
    ax.legend(fontsize=8)
    ax = axes[1]
    ax.plot(S["t_rel"], S["vm_memavailable_mb"], color=SERIES[1], label="VM'de kullanılabilir")
    ax.plot(S["t_rel"], S["mem_total"], color=NEUTRAL, label="yığının konteynerleri (toplam)")
    ax.set_xlabel("Zaman (sn)")
    ax.set_ylabel("MB")
    tr_axis(ax, "y", 0)
    ax.legend(fontsize=8)
    p = d["figures"] / "F1_broker_bellegi.png"
    finish(fig, p, "Sonuç deposu istek başına ne kadar bellek tutuyor?",
           f"{DOCKER} · S3api4, sabit 400 istek/sn × 180 sn, TTL 20 dk (ölçüm süresince hiçbir kayıt silinmez) · "
           f"doğrulamalar bitince istek başına {tr(m.get('bytes_per_request', np.nan) / 1024, 2)} KB",
           _src(d, "step23_memory_probe.csv"))
    out.append(p)
    rs = meta["record_sizes"]
    rows = [["İstek başına (used_memory artışı / istek)", f"{tr(m['bytes_per_request'] / 1024, 2)} KB"],
            ["Ön açıklama sunulan kayıt (MEMORY USAGE)", f"{tr(rs['served_record_bytes'] / 1024, 2)} KB"],
            ["Sunulamayan kayıt", f"{tr(rs['pending_record_bytes'] / 1024, 2)} KB"],
            ["Bildirim olayı", f"{tr_int(rs['notification_bytes_per_event'])} B"],
            ["VM'de kullanılabilir (ölçüm başı → en az)", f"{tr_int(round(S['vm_memavailable_mb'].iloc[0]))} → "
                                                          f"{tr_int(round(m['probe_vm_memavailable_mb_min']))} MB"],
            ["Bütçe (512 MB × 0,8)", f"{tr_int(round(m['budget_mb']))} MB → en çok {tr_int(m['max_records_in_ttl'])} kayıt / 20 dk"],
            ["K28 profilinin en kötü 20 dk'sı", f"{tr_int(m['k28_profile_worst_window_records'])} kayıt"],
            ["Uygulanan profilin en kötü 20 dk'sı", f"{tr_int(m['worst_ttl_window_records'])} kayıt"],
            ["Spec'in 48 sa TTL'iyle (ortalama hızda)", f"~{tr(m['mean_rate'] * 172800 * m['bytes_per_request'] / 2**30, 0)} GB"]]
    out += table(rows, ["Ölçü", "Değer"], d, "T1_bellek_butcesi", "Broker belleği ve profilin seçimi (D8)",
                 "Sonuç deposu noeviction Redis'te: kapasite ≈ hız × TTL × istek başına bayt.", col_widths=[5.5, 5.0],
                 align=["left", "left"])
    _readme(d, "Adım 23 — Bellek ölçümü: sonuç deposunun boyutu ve profilin seçimi (D8)",
            "K28'deki profil 20 dk TTL ile 4 GB'lık VM'e sığmıyordu; bu ölçüm profili daraltma kuralının verisidir.",
            [("F1_broker_bellegi.png", "Gönderilen istek ↔ broker belleği; VM'de kullanılabilir bellek")],
            [("T1_bellek_butcesi", "İstek başına bayt, bütçe, K28 ↔ uygulanan profil")],
            [("step23_memory_probe.csv", "Saniyelik: istek sayısı, broker belleği, bekleyen doğrulamalar, AOF, VM ve "
                                         "konteyner belleği"),
             ("step23_memory_probe.json", "Koşullar, türetilmiş değerler, kayıt boyutları")])
    return out


# ======================================================================== öncelik (K27 #10)
def oncelik() -> list:
    d = step_dirs(f"{STEP}/oncelik")
    f = d["data"] / "step23_priority_delays.csv"
    if not f.exists():
        return []
    D = pd.read_csv(f)
    Q = pd.read_csv(d["data"] / "step23_priority_quantiles.csv")
    RU = pd.read_csv(d["data"] / "step23_priority_runs.csv")
    meta = json.loads((d["data"] / "step23_priority.json").read_text())
    prof = meta["conditions"].get("profile")
    cond = (f"{DOCKER} · S3 ideal, API 4 süreç · {_prof_text(prof) if prof else ''} · koşul başına "
            f"{RU.groupby('cond').size().min()} tekrar (sıra dönüşümlü) · doğrulama gecikmesi = doğrulamanın bitişi − gönderim")
    out = []
    CC = {"oncelik_acik": SERIES[0], "oncelik_kapali": SERIES[1]}
    CL = {"oncelik_acik": "öncelik açık (adım 23)", "oncelik_kapali": "öncelik kapalı (adım 16–22)"}
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), sharey=True)
    for ax, (grp, sub, ttl) in zip(axes, (("sinira_yakin", "hepsi", "Sınıra yakın ön açıklamalar"),
                                          ("uzak", "hepsi", "Sınırdan uzak ön açıklamalar"))):
        for c in ("oncelik_acik", "oncelik_kapali"):
            g = Q[(Q.cond == c) & (Q.group == grp) & (Q.subset == sub)].groupby("q")["delay_s"].mean()
            ax.plot(g.values, g.index, color=CC[c], label=CL[c])
        ax.set_title(ttl, loc="left", fontsize=10)
        ax.set_xlabel("Doğrulama gecikmesi (sn)")
    axes[0].set_ylabel("Yüzdelik (tekrarların ortalaması)")
    axes[0].legend(fontsize=8)
    p = d["figures"] / "F1_gecikme_dagilimi.png"
    finish(fig, p, "Öncelik, sınıra yakın ön açıklamaların doğrulanmasını ne kadar öne alıyor?", cond,
           _src(d, "step23_priority_quantiles.csv"))
    out.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
    for ax, sub, ttl in zip(axes, ("hepsi", "ana_neden_degisen"),
                            ("Bütün doğrulamalar", "Ana nedeni değişenler (yanlış ön açıklamanın düzeltilme süresi)")):
        x = np.arange(2)
        for k, c in enumerate(("oncelik_acik", "oncelik_kapali")):
            g = D[(D.cond == c) & (D.subset == sub)]
            vals = [g[g.group == grp]["delay_p50_s"].mean() for grp in ("sinira_yakin", "uzak")]
            v95 = [g[g.group == grp]["delay_p95_s"].mean() for grp in ("sinira_yakin", "uzak")]
            ax.bar(x + (k - 0.5) * 0.36, vals, 0.34, color=CC[c], label=f"{CL[c]} p50")
            ax.scatter(x + (k - 0.5) * 0.36, v95, color=CC[c], marker="_", s=300, lw=2, label=f"{CL[c]} p95")
        ax.set_xticks(x, ["sınıra yakın", "uzak"])
        ax.set_ylabel("Gecikme (sn)")
        ax.set_title(ttl, loc="left", fontsize=10)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.35)   # gösterge p95 işaretlerini örtmesin
    axes[0].legend(fontsize=7, ncol=2, loc="upper left")
    p = d["figures"] / "F2_gruplar.png"
    finish(fig, p, "Doğrulama gecikmesi: sınıra yakın ↔ uzak, öncelik açık ↔ kapalı", cond,
           _src(d, "step23_priority_delays.csv"))
    out.append(p)
    tsf = d["data"] / "step23_priority_timeseries.csv.gz"
    if tsf.exists():
        T = pd.read_csv(tsf)
        fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), sharey=False)
        for c in ("oncelik_acik", "oncelik_kapali"):
            g = T[T.cond == c].assign(s=lambda x: np.floor(x.t_rel)).groupby("s")
            axes[0].plot(g["pending_verify"].mean().index, g["pending_verify"].mean(), color=CC[c], label=CL[c])
            axes[1].plot(g["pending_near"].mean().index, g["pending_near"].mean(), color=CC[c], label=CL[c])
        axes[0].set_ylabel("Bekleyen doğrulama (toplam)")
        axes[1].set_ylabel("Öncelikli kümede bekleyen")
        for ax in axes:
            ax.set_xlabel("Zaman (sn)")
            tr_axis(ax, "y", 0)
        axes[0].legend(fontsize=8)
        p = d["figures"] / "F3_bekleyenler.png"
        finish(fig, p, "Tepede biriken doğrulamalar ve öncelikli küme", cond, _src(d, "step23_priority_timeseries.csv.gz"))
        out.append(p)
    rows = []
    for c in ("oncelik_acik", "oncelik_kapali"):
        for grp, gl in (("sinira_yakin", "sınıra yakın"), ("uzak", "uzak"), ("hepsi", "hepsi")):
            for sub, sl in (("hepsi", "bütün"), ("ana_neden_degisen", "ana nedeni değişen")):
                g = D[(D.cond == c) & (D.group == grp) & (D.subset == sub)]
                if not len(g):
                    continue
                rows.append([CL[c], gl, sl, tr_int(int(g["n"].mean())), F(g["delay_p50_s"].mean()),
                             F(g["delay_p95_s"].mean()), F(g["delay_p99_s"].mean()), F(g["delay_max_s"].max()),
                             tr_int(int(g["unresolved"].sum()))])
    out += table(rows, ["Koşul", "Grup", "Alt küme", "n (ort.)", "p50 sn", "p95 sn", "p99 sn", "en çok sn", "Çözülmeyen"],
                 d, "T1_oncelik", "Doğrulama gecikmesi: öncelik açık ↔ kapalı (tekrarların ortalaması)",
                 "Sınıra yakın: |logit(p) − logit(eşik)| < δ (K4), yanıttaki olasılıktan (D6).",
                 col_widths=[2.6, 1.4, 1.9, 1.0, 0.9, 0.9, 0.9, 1.0, 1.1])
    rows = [[CL[r.cond], r.rep, "evet" if r.valid else "hayır", tr_int(int(r.n_requests)), tr_int(int(r.n_http_errors)),
             tr_int(int(r.n_retried)), P(r.served_share), P(r.near_share_served),
             P(r.near_label_agreement, 2) if pd.notna(r.near_label_agreement) else "—", F(r.peak_first_p95_ms),
             F(r.peak_ready_p95_ms), tr_int(int(r.pending_max)), F(r.urgent_treeshap_peak_ms, 2)] for r in RU.itertuples()]
    out += table(rows, ["Koşul", "Tekrar", "Geçerli", "İstek", "Hata", "Yeniden\ndeneme", "Sunulan", "Sınıra yakın\n(sunulan)",
                        "Etiket\nuyumu", "Tepe ilk\nyanıt p95 ms", "Tepe hazır\np95 ms", "Bekleyen\nen çok",
                        "Tepe TreeSHAP\nms"], d, "T2_kosumlar", "Öncelik koşumları: acil hat etkileniyor mu?",
                 "Etiket uyumu: sunucunun öncelik etiketi (tam p) ↔ istemcinin 6 haneli p'den bandı (yalnızca öncelik açık).",
                 col_widths=[2.6, 0.7, 0.8, 1.0, 0.7, 1.0, 0.9, 1.1, 0.9, 1.1, 1.1, 1.0, 1.1])
    _readme(d, "Adım 23 — Sınıra yakın ön açıklamaların doğrulamada önceliği (K27 #10, D1)",
            "S3 ideal (API 4 süreç), kısa tepe-vadi profili; öncelik açık ↔ kapalı, koşul başına 3 tekrar.",
            [("F1_gecikme_dagilimi.png", "Doğrulama gecikmesinin yüzdelikleri: sınıra yakın / uzak, açık / kapalı"),
             ("F2_gruplar.png", "p50 / p95 gecikme; bütün doğrulamalar ve ana nedeni değişenler"),
             ("F3_bekleyenler.png", "Bekleyen doğrulamalar ve öncelikli küme (zaman serisi)")],
            [("T1_oncelik", "Grup × alt küme gecikmeleri"), ("T2_kosumlar", "Koşum başına: hata, sunulan pay, acil hat")],
            [("step23_priority_delays.csv", "Koşum × grup × alt küme: n, gecikme p50/p95/p99/en çok"),
             ("step23_priority_quantiles.csv", "Gecikme yüzdelikleri (1–99)"),
             ("step23_priority_runs.csv", "Koşum özetleri"),
             ("step23_priority_timeseries.csv.gz", "Saniyelik kuyruklar"),
             ("step23_priority_requests_sample.csv.gz", "%5 istek örneklemi"),
             ("step23_priority.json", "Koşullar")])
    return out


# ======================================================================== uzun koşum (spec §7.3)
def e2e() -> list:
    d = step_dirs(f"{STEP}/e2e")
    f = d["data"] / "step23_e2e_summary.csv"
    if not f.exists():
        return []
    SM = pd.read_csv(f).set_index("system")
    SEC = pd.read_csv(d["data"] / "step23_e2e_seconds.csv.gz")
    W = pd.read_csv(d["data"] / "step23_e2e_windows30.csv")
    CY = pd.read_csv(d["data"] / "step23_e2e_cycles.csv")
    meta = json.loads((d["data"] / "step23_e2e_runs.json").read_text())
    prof = meta["runs"][0]["profile"]
    systems = [s for s in ORDER if s in SM.index]
    cond = f"{COND0} · {_prof_text(prof)}"
    out = []

    def roll(s, n=10):
        return s.rolling(n, min_periods=1, center=True).mean()

    # F1: bütün koşum
    panels = [("sent", "Gönderim (istek/sn)"), ("first_p95", "İlk yanıt p95 (ms)"), ("ready_p95", "Açıklama hazır p95 (ms)"),
              ("urgent_depth", "Acil kuyruk"), ("pending_verify", "Bekleyen doğrulama"), ("cpu_total", "CPU (çekirdek)")]
    for name, sl, ttl in (("F1_zaman_serisi", None, "İki saat boyunca üç sistem: gecikme, kuyruklar, CPU"),
                          ("F2_bir_dongu", (prof["cycle"][0] - 120, prof["cycle"][0] + prof["cycle"][1] + 300),
                           "Bir tepenin yakından görünüşü (1. döngü)")):
        fig, axes = plt.subplots(len(panels), 1, figsize=(12.5, 12), sharex=True)
        for s in systems:
            g = SEC[SEC.system == s].sort_values("sec")
            if sl:
                g = g[(g.sec >= sl[0]) & (g.sec <= sl[1])]
            x = g["sec"] / 60
            for ax, (col, yl) in zip(axes, panels):
                if col in g and g[col].notna().any():
                    ax.plot(x, roll(g[col], 10 if sl is None else 3), color=COLOR[s], lw=0.9, label=LABEL[s])
        for ax, (col, yl) in zip(axes, panels):
            ax.set_ylabel(yl, fontsize=8)
            if col in ("first_p95", "ready_p95"):
                ax.set_yscale("log")
        axes[-1].set_xlabel("Zaman (dk)")
        axes[0].legend(fontsize=7.5, ncol=3, loc="upper right")
        p = d["figures"] / f"{name}.png"
        finish(fig, p, ttl, cond + (" · 10 sn kayan ortalama" if sl is None else " · 3 sn kayan ortalama"),
               _src(d, "step23_e2e_seconds.csv.gz"))
        out.append(p)

    # F3: bellek (sızıntı)
    grps = [("mem_total", "Yığının toplamı"), ("mem_api", "API"), ("mem_urgent", "Acil worker'lar"),
            ("mem_broker", "Broker Redis")]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 7))
    for ax, (col, ttl) in zip(axes.ravel(), grps):
        for s in systems:
            g = SEC[SEC.system == s].sort_values("sec")
            if col in g and g[col].notna().any():
                ax.plot(g["sec"] / 60, roll(g[col], 30), color=COLOR[s], lw=1, label=LABEL[s])
        ax.set_title(ttl, loc="left", fontsize=10)
        ax.set_ylabel("MB")
        ax.set_xlabel("Zaman (dk)")
        tr_axis(ax, "y", 0)
    axes[0, 0].legend(fontsize=7)
    p = d["figures"] / "F3_bellek.png"
    finish(fig, p, "Bellek zamanla artıyor mu? (sızıntı denetimi)", cond + " · 30 sn kayan ortalama; konteyner belleği "
           "= kullanım − etkin olmayan dosya önbelleği", _src(d, "step23_e2e_seconds.csv.gz"))
    out.append(p)

    # F4: döngü başına p99 (bozulma)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    for ax, (col, ttl) in zip(axes, (("first_p99", "İlk yanıt p99 (ms)"), ("ready_p99", "Açıklama hazır p99 (ms)"),
                                     ("urgent_treeshap_ms", "Acil TreeSHAP ort. (ms)"))):
        for s in systems:
            for ph, ls in (("tepe", "-"), ("durgun_sonra", "--")):
                g = CY[(CY.system == s) & (CY.phase == ph)].sort_values("cycle")
                if col in g and g[col].notna().any():
                    ax.plot(g["cycle"] + 1, g[col], marker="o", ls=ls, color=COLOR[s],
                            label=f"{LABEL[s].split(' (')[0]} · {'tepe' if ph == 'tepe' else 'durgun'}")
        ax.set_title(ttl, loc="left", fontsize=10)
        ax.set_xlabel("Döngü")
        ax.set_xticks(range(1, prof["n_cycles"] + 1))
        if col != "urgent_treeshap_ms":
            ax.set_yscale("log")
    axes[0].legend(fontsize=6.5)
    p = d["figures"] / "F4_dongu_basina.png"
    finish(fig, p, "Gecikme döngüden döngüye bozuluyor mu?", cond, _src(d, "step23_e2e_cycles.csv"))
    out.append(p)

    # F5: iki süre (S3) ve sistemler
    SAMP = pd.read_csv(d["data"] / "step23_e2e_requests_sample.csv.gz")
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    for s in systems:
        g = SAMP[(SAMP.system == s) & (SAMP.http == 200)]
        v = np.sort(g["ready_ms"].dropna())
        ax.plot(v, np.linspace(0, 1, len(v)), color=COLOR[s], label=f"{LABEL[s]}: açıklama hazır")
        if s == "S3api4":
            o = np.sort(g["own_ms"].dropna())
            ax.plot(o, np.linspace(0, 1, len(o)), color=COLOR[s], ls="--", label="S3: kişinin kendi gerçek açıklaması")
    ax.set_xscale("log")
    ax.set_xlabel("Gönderimden itibaren süre (ms, log)")
    ax.set_ylabel("Birikimli pay")
    ax.legend(fontsize=7.5, loc="lower right")
    p = d["figures"] / "F5_iki_sure.png"
    finish(fig, p, "Açıklama ne zaman hazır? S3'te ön açıklama ↔ kendi gerçek açıklaması", cond + " · %5 istek örneklemi",
           _src(d, "step23_e2e_requests_sample.csv.gz"))
    out.append(p)

    # F6: spec anlık görüntüleri (30 sn) — S3
    w3 = W[W.system == "S3api4"].sort_values("t_rel")
    if len(w3):
        fig, axes = plt.subplots(3, 1, figsize=(12.5, 7.5), sharex=True)
        x = w3["t_rel"] / 60
        axes[0].plot(x, w3["hit_rate"], color=SERIES[0], label="hit")
        axes[0].plot(x, w3["served_rate"], color=SERIES[0], ls="--", label="sunulan (served)")
        axes[0].set_ylabel("Pay")
        axes[0].legend(fontsize=8)
        axes[1].plot(x, w3["discrepancy_rate"], color=SERIES[1], label="kritik tutarsızlık (doğrulananlar)")
        axes[1].axhline(0.25, color=NEUTRAL, ls=":", lw=0.9)
        axes[1].set_ylabel("Pay")
        axes[1].legend(fontsize=8)
        axes[2].plot(x, w3["own_p50"] / 1e3, color=SERIES[0], label="kendi açıklaması p50")
        axes[2].plot(x, w3["own_p95"] / 1e3, color=SERIES[0], ls="--", label="p95")
        axes[2].set_ylabel("sn")
        axes[2].set_xlabel("Zaman (dk; gönderim penceresi)")
        axes[2].legend(fontsize=8)
        p = d["figures"] / "F6_s3_anlik_goruntuler.png"
        finish(fig, p, "S3'ün 30 sn'lik anlık görüntüleri: kapsam, tutarsızlık, doğrulama süresi", cond,
               _src(d, "step23_e2e_windows30.csv"))
        out.append(p)

    # F7: geçerlilik
    fig, axes = plt.subplots(2, 1, figsize=(12.5, 5.2), sharex=True)
    for s in systems:
        g = W[W.system == s].sort_values("t_rel")
        axes[0].plot(g["t_rel"] / 60, g["host_external_cpu"], color=COLOR[s], lw=0.9, label=LABEL[s])
    axes[0].axhline(18, color=NEUTRAL, ls=":")
    axes[0].set_ylabel("VM dışı CPU (%)")
    axes[0].legend(fontsize=7)
    for s in systems:
        g = SEC[SEC.system == s].sort_values("sec")
        axes[1].plot(g["sec"] / 60, roll(g["lateness_ms"], 30), color=COLOR[s], lw=0.9)
    axes[1].axhline(10, color=NEUTRAL, ls=":")
    axes[1].set_ylabel("İstemci gecikmesi (ms)")
    axes[1].set_xlabel("Zaman (dk)")
    p = d["figures"] / "F7_gecerlilik.png"
    finish(fig, p, "Ölçüm geçerliliği: dış yük ve istemcinin zaman çizelgesi", cond, _src(d, "step23_e2e_windows30.csv"))
    out.append(p)

    # F8: CPU bileşenleri
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
    comps = [("cpu_api", "API"), ("cpu_urgent", "acil"), ("cpu_verify", "doğrulama"), ("cpu_dispatch", "sevkiyat+Beat"),
             ("cpu_broker", "broker"), ("cpu_cache", "cache")]
    for ax, ph in zip(axes, ("tepe", "durgun")):
        bottom = np.zeros(len(systems))
        for k, (col, lab) in enumerate(comps):
            vals = []
            for s in systems:
                g = SEC[SEC.system == s]
                ph_s = W[(W.system == s)]
                secs_ph = set()
                for _, r in ph_s.iterrows():
                    if (r["phase"] == "tepe") == (ph == "tepe"):
                        secs_ph.update(range(int(r["t_rel"]), int(r["t_rel"]) + 30))
                gg = g[g["sec"].isin(secs_ph)]
                vals.append(gg[col].mean() if col in gg else 0.0)
            vals = np.nan_to_num(np.array(vals, dtype=float))
            ax.bar(range(len(systems)), vals, bottom=bottom, color=(SERIES + [NEUTRAL, "#9ec5f4", "#f2a27f", "#cde2fb"])[k],
                   label=lab)
            bottom += vals
        ax.set_xticks(range(len(systems)), [LABEL[s].split(" (")[0] for s in systems], fontsize=8)
        ax.set_ylabel("Çekirdek (ortalama)")
        ax.set_title("Tepe pencereleri" if ph == "tepe" else "Durgun pencereler", loc="left", fontsize=10)
    axes[0].legend(fontsize=7)
    p = d["figures"] / "F8_cpu_bilesenleri.png"
    finish(fig, p, "CPU nereye gidiyor? Tepe ↔ durgun dönem", cond, _src(d, "step23_e2e_seconds.csv.gz"))
    out.append(p)

    # tablolar
    def g(s, k):
        return SM.loc[s, k] if k in SM.columns else np.nan

    rows = []
    for s in systems:
        rows.append([LABEL[s], tr_int(int(g(s, "n_requests"))), P(g(s, "http_error_share"), 3), tr_int(int(g(s, "n_retried"))),
                     P(g(s, "served_share")), F(g(s, "first_p50"), 2), F(g(s, "first_p99")),
                     F(g(s, "ready_p50"), 2), F(g(s, "ready_p99")), F(g(s, "ready_peak_p99")),
                     F(g(s, "cpu_peak_cores_30s"), 2), F(g(s, "cpu_ms_per_request"), 2), F(g(s, "mem_total_max"), 0)])
    out += table(rows, ["Sistem", "İstek", "HTTP hata", "Yeniden\ndeneme", "Sunulan", "İlk yanıt\np50 ms",
                        "İlk yanıt\np99 ms", "Hazır\np50 ms", "Hazır\np99 ms", "Tepede hazır\np99 ms", "Tepe CPU\nçekirdek",
                        "CPU ms /\nistek", "Bellek en\nçok MB"], d, "T1_sistem_ozeti",
                 "Uzun koşum: üç sistem (2'şer saat, aynı profil)",
                 "Tepe CPU: 30 sn kayan ortalamanın en büyüğü. CPU ms / istek: bütün koşumun çekirdek-saniyesi / istek.",
                 col_widths=[3.4, 1.2, 1.0, 1.0, 0.9, 1.0, 1.0, 1.0, 1.0, 1.2, 1.0, 1.0, 1.0])
    rows = []
    for s in systems:
        for r in CY[CY.system == s].sort_values(["cycle", "phase"]).itertuples():
            rows.append([LABEL[s].split(" (")[0], r.cycle + 1, r.phase.replace("_", " "), tr_int(int(r.n)), F(r.first_p99),
                         F(r.ready_p99), F(r.own_p95 / 1e3, 1) if pd.notna(r.own_p95) else "—",
                         F(r.urgent_treeshap_ms, 2), P(r.served_rate), P(r.discrepancy_rate),
                         F(r.cpu_total_mean, 2), F(r.mem_total_end, 0)])
    out += table(rows, ["Sistem", "Döngü", "Aşama", "İstek", "İlk yanıt\np99 ms", "Hazır\np99 ms", "Kendi\np95 sn",
                        "Acil\nTreeSHAP ms", "Sunulan", "Tutarsızlık", "CPU ort.\nçekirdek", "Bellek\nsonu MB"],
                 d, "T2_dongu_basina", "Döngü ve aşama başına (bozulma denetimi)",
                 col_widths=[2.0, 0.8, 1.3, 1.0, 1.0, 1.0, 1.0, 1.1, 0.9, 1.0, 1.0, 1.0])
    rows = []
    for s in systems:
        for col, lab in (("mem_total", "toplam"), ("mem_api", "API"), ("mem_urgent", "acil worker'lar"),
                         ("mem_verify", "doğrulama worker'ı"), ("mem_broker", "broker Redis"), ("mem_cache", "cache Redis")):
            k = f"{col}_slope_mb_per_h"
            if k in SM.columns and pd.notna(SM.loc[s, k]):
                rows.append([LABEL[s].split(" (")[0], lab, F(SM.loc[s, k], 1), F(SM.loc[s, f"{col}_max"], 0)])
    if "broker_used_mb_max" in SM.columns:
        for s in systems:
            if pd.notna(SM.loc[s, "broker_used_mb_max"]):
                rows.append([LABEL[s].split(" (")[0], "broker used_memory (en çok)", "—", F(SM.loc[s, "broker_used_mb_max"], 0)])
            if "vm_memavailable_mb_min" in SM.columns and pd.notna(SM.loc[s, "vm_memavailable_mb_min"]):
                rows.append([LABEL[s].split(" (")[0], "VM'de kullanılabilir (en az)", "—", F(SM.loc[s, "vm_memavailable_mb_min"], 0)])
    out += table(rows, ["Sistem", "Bileşen", "Eğim MB/sa\n(1. döngüden sonra)", "En çok MB"], d, "T3_bellek_egimi",
                 "Bellek eğimi: sızıntı belirtisi var mı?",
                 "Eğim: 1. döngüden sonraki saniyelik belleğe doğrusal uyum. TTL (S2/S3) ve sınırlı depo (S1, D9) yüzünden "
                 "kayıtlar ilk 20 dk'da birikip platoya ulaşmalı.", col_widths=[2.4, 2.6, 1.8, 1.2])
    if "S3api4" in SM.index:
        s = "S3api4"
        rows = [["Doğrulanacak ön açıklama", tr_int(int(g(s, "n_verification")))],
                ["Toplama süresinde (18 dk) doğrulanan pay", P(g(s, "verified_share"), 2)],
                ["Doğrulama gecikmesi p50 / p95 / p99 / en çok (sn)",
                 f"{F(g(s, 'verify_delay_s_p50'))} / {F(g(s, 'verify_delay_s_p95'))} / {F(g(s, 'verify_delay_s_p99'))} / "
                 f"{F(g(s, 'verify_delay_s_max'))}"],
                ["Kritik tutarsızlık (canlı, bütün / sınıra yakın)", f"{P(g(s, 'discrepancy_rate'))} / {P(g(s, 'discrepancy_rate_near'))}"],
                ["Sunulan / hit / sınıra yakın pay", f"{P(g(s, 'served_share'))} / {P(g(s, 'hit_share'))} / {P(g(s, 'near_share'))}"],
                ["Kendi açıklaması p50 / p95 / p99 (sn)", f"{F(g(s, 'own_p50') / 1e3)} / {F(g(s, 'own_p95') / 1e3)} / "
                                                         f"{F(g(s, 'own_p99') / 1e3)}"],
                ["Tepede TreeSHAP kayması (son döngü / ilk)", P(g(s, "treeshap_drift_last_vs_first"))]]
        out += table(rows, ["S3 iki aşamalı model", "Değer"], d, "T4_s3_dogrulama", "S3: doğrulama hattı uzun koşumda",
                     "Doğrulama tavanı 200/sn (K21); son tarih 24 sa, koşum boyunca hiç devreye girmedi.",
                     col_widths=[5.5, 4.5], align=["left", "left"])
    # ablation ↔ e2e (spec §7.3: yan yana)
    a22 = d["base"].parent.parent / "step22_karsilastirmalar" / "sistem" / "data" / "step22_load_tepe_profili_api4.csv"
    if a22.exists():
        A = pd.read_csv(a22)
        A = A[A.cond.str.endswith("tepe_ustu")].groupby("system")[["tepe_ready_ms_p95", "tepe_cpu_cores_peak"]].mean() \
            if "tepe_ready_ms_p95" in A.columns else None
        rows = []
        for s in ("S3api4", "S2api4"):
            if s in SM.index:
                rows.append([LABEL[s], F(A.loc[s, "tepe_ready_ms_p95"]) if A is not None and s in A.index else "—",
                             F(g(s, "ready_peak_p95")), F(A.loc[s, "tepe_cpu_cores_peak"], 2) if A is not None and s in A.index else "—",
                             F(g(s, "cpu_peak_cores_30s"), 2)])
        out += table(rows, ["Sistem", "Adım 22 tepe (739/sn × 15 sn)\nhazır p95 ms", "Adım 23 tepeler\nhazır p95 ms",
                            "Adım 22 tepe CPU\nçekirdek", "Adım 23 tepe CPU\nçekirdek"], d, "T5_adim22_ile",
                     "Kısa tepe ölçümü (adım 22) ↔ uzun koşum (adım 23)",
                     "Spec §7.3: ablation ve uçtan uca sonuçlar yan yana, biri diğerinin yerine geçmez. Tepe biçimleri farklı "
                     "(adım 22: 15 sn basamak; adım 23: 3 dk yumuşak tepe, 865/sn).", col_widths=[3.4, 2.4, 2.0, 2.0, 2.0])
    _readme(d, "Adım 23 — Uçtan uca uzun koşum (spec §7.3): S3 / S2 / S1, 2'şer saat",
            "Bütün sistem Docker Compose'da, dedup dışında hiçbir bileşen kapatılmadan (D3), tepe-vadi profiliyle; "
            "istek düzeyindeki tam veri git dışında (code/artifacts/step23/raw.noindex/, K28 #4).",
            [("F1_zaman_serisi.png", "İki saat: gönderim, ilk yanıt ve hazır p95, kuyruklar, CPU"),
             ("F2_bir_dongu.png", "1. döngünün tepesi yakından"),
             ("F3_bellek.png", "Konteyner grubu başına bellek (sızıntı denetimi)"),
             ("F4_dongu_basina.png", "Döngü başına p99 ve TreeSHAP (bozulma denetimi)"),
             ("F5_iki_sure.png", "Açıklamanın hazır olması; S3'te kendi gerçek açıklaması (CDF)"),
             ("F6_s3_anlik_goruntuler.png", "S3: 30 sn'lik hit/served, tutarsızlık, doğrulama süresi"),
             ("F7_gecerlilik.png", "VM dışı CPU ve istemci gecikmesi"),
             ("F8_cpu_bilesenleri.png", "CPU'nun bileşenlere dağılımı, tepe ↔ durgun")],
            [("T1_sistem_ozeti", "Sistem başına süreler, hata, CPU, bellek"),
             ("T2_dongu_basina", "Döngü × aşama"), ("T3_bellek_egimi", "Bellek eğimi"),
             ("T4_s3_dogrulama", "S3 doğrulama hattı"), ("T5_adim22_ile", "Adım 22 kısa tepe ↔ adım 23")],
            [("step23_e2e_summary.csv", "Sistem başına özet"),
             ("step23_e2e_seconds.csv.gz", "Saniyelik: gönderim, gecikme yüzdelikleri, kuyruklar, broker, VM, konteyner "
                                           "CPU/bellek, dış CPU"),
             ("step23_e2e_windows30.csv", "Spec'in 30 sn anlık görüntüleri ve pencere geçerliliği"),
             ("step23_e2e_cycles.csv", "Döngü × aşama"), ("step23_e2e_requests_sample.csv.gz", "%5 istek örneklemi"),
             ("step23_e2e_runs.json", "Koşullar ve koşum kayıtları")])
    return out


def step23() -> list:
    """K30 sonrası (2026-10-27): yeni klasörde öncelik ölçümü (adım 23 başı, geçerli) + K30 yük ölçümleri. K28 uzun
    koşumu, kalibrasyonu ve bellek ölçümü results/step23_eski_v1/'de (arşiv; görselleri taşınmadan önce üretildi).
    root / bellek / e2e fonksiyonları o arşivin yeniden üretimi için duruyor (verileri yeni klasörde yok → boş döner)."""
    from benchmark.reports_step23_k30 import k30
    out = oncelik() + k30()
    d = step_dirs(STEP)
    txt = ["# Adım 23 — Uçtan uca yük ölçümleri (K30) ve doğrulamada sınıra-yakınlık önceliği", "",
           "Kararlar: ILERLEME.md → K28, K30 (kullanıcı) ve mdDosyalari/verilenKararlarAdim23.md (D1–). Ham veri git "
           "dışında (`~/fastxai_raw.noindex/step23/`); buradaki her görsel yalnızca `data/` klasörlerinden "
           "`python -m benchmark.generate_reports step23` ile üretilir (veri: `benchmark.k30_summary`, öncelik: "
           "`benchmark.e2e_summary priority`).", "",
           "İlk ölçümler (K28 profili, tek yük düzeyi, 2'şer saat) **eski sonuçlar** olarak "
           "[`../step23_eski_v1/`](../step23_eski_v1/README.md) klasöründe.", "",
           "| Klasör | İçerik |", "|---|---|",
           "| `figures/`, `tables/`, `data/` | K30 kalibrasyonu ve planı, yük profilleri, bütün denemeler, takılma taraması |",
           "| [`tarama/`](tarama/README.md) | Yük taraması: gecikme–yük eğrileri, kırılma noktaları, CPU |",
           "| [`tepe_vadi/`](tepe_vadi/README.md) | S1'in kapasitesinin altında ve üstünde tepe (3 tekrar) |",
           "| [`dayaniklilik/`](dayaniklilik/README.md) | Her sistem 2 saat: sızıntı ve döngüden döngüye kötüleşme |",
           "| [`oncelik/`](oncelik/README.md) | Sınıra yakınların doğrulamada önceliği: açık ↔ kapalı (K27 #10, D1) |", "",
           "Kök grafik ve tablolar:", "",
           "| Dosya | Ne gösteriyor |", "|---|---|",
           "| `figures/F1_yuk_profilleri.png` | Tepe-vadi ve dayanıklılık profilleri, ölçülen kapasiteler |",
           "| `tables/T1_kalibrasyon_plan` | Kalibrasyon (C1, C2, C3, istemci tavanı) ve plan |",
           "| `tables/T2_protokol` | Bütün denemeler ve geçerlilik |"]
    (d["base"] / "README.md").write_text("\n".join(txt) + "\n", encoding="utf-8")
    return out


__all__ = ["step23", "TEXT_2"]
