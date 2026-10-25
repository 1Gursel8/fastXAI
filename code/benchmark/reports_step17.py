"""Adım 17 rapor görselleri — YALNIZCA kayıtlı veriden (results/step17_beat_sevkiyat/data/), ölçüm yapmaz (K19).

  .venv/bin/python -m benchmark.generate_reports step17
Veri: benchmark/dispatch_check.py.
"""
import json

import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from benchmark.report_style import (NEUTRAL, SERIES, SURFACE, TEXT, TEXT_2, apply_style, finish, plt, step_dirs, table,
                                    tr, tr_axis, tr_int)

STEP17 = "step17_beat_sevkiyat"
COND_LABEL = {"dogrulama_kapali": "Doğrulama kapalı", "geri_basinc_acik": "Doğrulama açık,\ngeri basınç açık",
              "geri_basinc_kapali": "Doğrulama açık,\ngeri basınç kapalı"}
COND_SHORT = {"dogrulama_kapali": "Doğrulama kapalı", "geri_basinc_acik": "Geri basınç açık (sistem)",
              "geri_basinc_kapali": "Geri basınç kapalı"}
COND_COLOR = {"dogrulama_kapali": NEUTRAL, "geri_basinc_acik": SERIES[0], "geri_basinc_kapali": SERIES[1]}
COND_ORDER = ["dogrulama_kapali", "geri_basinc_acik", "geri_basinc_kapali"]
ROLE_LABEL = {"urgent1": "Acil worker", "verify1": "Doğrulama worker'ı", "api_istemci": "API + istemci",
              "dispatch1": "Sevkiyat worker'ı", "beat": "Beat"}

# Kararlar: ILERLEME.md → K21 ve adım 17 raporuyla aynı içerik (belge tablosu, ölçüm değil)
STEP17_DECISIONS = [
    ["Sevkiyat görevi nerede çalışsın?", "Ayrı kuyruk (shap.dispatch) +\nmodeli yüklemeyen hafif worker",
     "Varsayılan kuyruk acil kuyruk: dolduğunda sevkiyat da\nbeklerdi ve son tarihi geçenler sevk edilemezdi"],
    ["Sevkiyat hızı ve geri basınç", "Kuyruğu sınırlı doldur: 5 sn'de bir;\nacil ≤ 20 ise doğrulama kuyruğunda\n≤ 2 toplu iş bekleyecek kadar parti",
     "Spec (60 sn'de 1 parti) ~8 doğrulama/sn tavanı demek;\nsınırsız sevk ise broker'da yığılma ve son tarih\ndenetiminin kaybı"],
    ["Son tarihi geçenler", "500'lük parçalar, hepsi o turda,\ngeri basınçtan bağımsız",
     "Tek görevde binlerce kayıt yüzlerce MB'lık\nmesaj olurdu"],
    ["Acil hattın etkilenmediği nasıl sınanır?", "Test deterministik (yönlendirme,\nkuyruklar, geri basınç); gecikme\nfarkı ölçümde raporlanır",
     "Bu makinede CPU ortak ve gecikme gürültülü;\np95 eşikli test ara sıra kalırdı"],
    ["İlk ölçüm soruyu yanıtlayamadı:\nyeniden nasıl ölçülsün?", "Yeni tasarım (tepe 600/sn × 15 sn,\nson tarih 60 sn, arka plan denetimi);\nilk ölçüm 'aşırı yük senaryosu' eki",
     "Aşırı yükte geri basınç sürekli açık, doğrulamaların\n%81'i son tarihe takıldı; dış yük koşumlar arasında\nfarklıydı. İlk veri son tarih güvencesini gösteriyor"],
]
STEP17_BUGS = [
    ["Ölçüm: doğrulama kapalı koşulda 'bitti mi?'\ndenetimi olmayan doğrulamayı bekledi", "Kısa deneme koşumu\n(CPU ortalaması tutarsızdı)",
     "Koşul 120 sn zaman aşımına\nkadar sürdü; CPU ortalaması\nsulandı", "Oran 0'da ön açıklamalar\nbeklenmiyor"],
    ["Ölçüm: özetin 'conditions' anahtarı\nkoşul kaydını eziyordu", "Kısa deneme çıktısı",
     "JSON'da makine, profil, commit\nbilgisi kayboluyordu", "Özet 'by_condition' adını aldı"],
    ["Ölçüm: kilit özetindeki 'hepsi bir kez'\nbayrağı çift işlemeyi saymıyordu", "Kısa deneme çıktısı\n(kilitsizde 6.000 çift, bayrak true)",
     "Yanıltıcı özet", "'exactly_once' ayrı bayrak"],
    ["Ölçüm tasarımı: ilk koşul sistematik\nolarak yavaş çıktı (sıra etkisi)", "Kısa deneme: doğrulama kapalı,\nacil hatta en yavaş",
     "Koşul farkı ile makinenin durumu\nkarışıyordu", "Koşullar iki kez, ters sırayla\n(ABC, CBA) koşuluyor"],
    ["Özet: 'ulaşılan istek hızı' iki tekrarı\nüst üste sayıyordu", "Tam ölçüm çıktısı\n(tepede 1.399 istek/sn)",
     "Hız iki kat görünüyordu\n(ham veri doğru)", "Koşum ve dilim başına hesap;\nözet ölçümsüz yeniden üretildi"],
    ["Ölçüm sonunda çağrılan rapor üreticisi\n(step17) yazılmamıştı", "Tam ölçüm ImportError ile bitti\n(veri yazıldıktan sonra)",
     "Görsel, README ve belgeler\nüretilmeden kaldı (adım yarım)", "reports_step17.step17 yazıldı,\nREPORTS'a eklendi, test eklendi"],
    ["Koşullara 'commit'lenmemiş değişiklik yok'\nyazılıyordu (adım 16 betiğinde de)", "İnceleme: kod commit'lenmemişken\nJSON'da false",
     "Ölçümün hangi kodla yapıldığı\nyanlış görünüyordu", "git depo kökünde çalıştırılıyor\n(report_style.git_info);\nilk ölçümün kaydı düzeltildi"],
    ["Ölçüm tasarımı: tepede acil hatta gelen iş\n(~382/sn) kapasiteyi (~300/sn) aşıyordu;\nson tarih (15 sn) aşırı yükten kısaydı", "Tam ölçüm: geri basınç turların\n%73'ünde açık, %81 son tarihte",
     "Geri basıncın yük kaydırması\ngözlenemedi", "Tepe 600/sn × 15 sn,\nölçüm son tarihi 60 sn"],
    ["Koşumlar arasında dış arka plan yükü\n(ilk yorum 'ısınma' idi; yanlış)", "İnceleme: sistem CPU'su − bizim\nsüreçler; 3.–4. koşumda ~%43",
     "Koşul farkı dış yükle\nkarışıyordu (aynı koşulun\ntekrarları 2–3 kat farklı)", "Soğuma + boşta CPU kapısı;\ndış yükü yüksek koşum geçersiz,\ntekrarlanır; Redis CPU'su da izleniyor"],
    ["Yeni ölçümün ilk denemesinde Mac uykuya\ngeçti (pil, 1 dk sistem uykusu)", "2. koşum 18 dk'da başladı;\npmset günlüğü: Idle Sleep",
     "Uyku süresi ölçüme karışırdı;\ndeneme durduruldu", "caffeinate -dimu altında ölçüm;\nanlık görüntü boşluğu > 2 sn\nolan koşum geçersiz"],
]


def load17(d, overload: bool = False):
    from benchmark.dispatch_check import data_files
    f = data_files(d["data"], overload)
    rep = json.loads(f["json"].read_text())
    R = pd.read_csv(f["requests"], low_memory=False)
    S = pd.read_csv(f["snapshots"])
    T = pd.read_csv(f["ticks"])
    L = pd.read_csv(f["lock"])
    return rep, R, S, T, L


def cond17(rep) -> str:
    c = rep["conditions"]
    prof = " → ".join(f"{p['seconds']} sn × {p['rate_per_s']}/sn" for p in c["profile"])
    return (f"Profil: {prof} · {c['urgent_workers']} acil + {c['verify_workers']} doğrulama worker'ı + sevkiyat + Beat · "
            f"ölçüm için kısaltıldı: Beat aralığı {c['dispatch_interval_seconds_measured']} sn (sistemde "
            f"{c['dispatch_interval_seconds_system']}), son tarih {c['max_verification_delay_seconds_measured']} sn "
            f"(sistemde 24 sa) · her koşul 2 kez (ABC, CBA), yalnızca geçerli koşumlar · Apple M1, 8 GB")


def flow17(path, cond):
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0.2, 5.7)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc="#ffffff", ec=color, lw=1.6))
        ax.text(x + 0.15, y + h - 0.2, title, fontsize=9.5, fontweight="bold", color=TEXT, va="top")
        ax.text(x + 0.15, y + h - 0.52, body, fontsize=8.2, color=TEXT_2, va="top", linespacing=1.35)

    def arrow(x1, y1, x2, y2, label=None, dx=0.0, dy=0.12):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.2, color=TEXT_2))
        if label:
            ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, label, fontsize=8, color=TEXT_2, ha="center")

    box(0.2, 3.9, 2.4, 1.6, "1. Bekleyen doğrulamalar", "Redis sıralı kümesi\nskor = yazılma zamanı\n(adım 16, değişmedi)", NEUTRAL)
    box(0.2, 1.4, 2.4, 1.9, "2. Beat", "her 5 sn'de bir\nsevkiyat görevini\nshap.dispatch kuyruğuna atar\n(süresi geçen tur atılır)", SERIES[0])
    box(3.1, 1.4, 2.6, 4.1, "3. Sevkiyat turu", "hafif worker, model yok\n\nkilit al (redis-py lock)\n  alınamazsa: turu atla\n\na) son tarihi geçenler\n   → KOŞULSUZ, 500'lük\n   parçalar, en eski önce\n\nb) acil kuyruk > 20 ise\n   taze parti YOK", SERIES[0])
    box(6.2, 3.0, 2.5, 2.5, "4. Taze parti", "acil ≤ 20 ise:\nboş yer = 2 − doğrulama\nkuyruğundaki toplu iş\n→ en eski kayıtlardan\nboş yer × 500 kayıt", SERIES[0])
    box(6.2, 0.4, 2.5, 2.1, "Tur özeti", "derinlikler, sevk edilen,\nkoşulsuz, geri basınç\n→ tur akışı (ölçüm,\n/health, arayüz)", NEUTRAL)
    box(9.2, 3.0, 2.1, 2.5, "5. shap.verify", "≤ 500 kayıtlık görevler\n→ doğrulama worker'ı\n(toplu TreeSHAP, adım 16)\n\ngönderimden SONRA\nkümeden silinir", SERIES[1])
    arrow(2.6, 2.35, 3.1, 2.35)
    arrow(2.6, 4.7, 3.1, 4.7)
    arrow(5.7, 4.25, 6.2, 4.25)
    arrow(5.7, 1.45, 6.2, 1.45)
    arrow(8.7, 4.25, 9.2, 4.25)
    ax.add_patch(FancyArrowPatch((5.7, 3.3), (9.2, 3.25), arrowstyle="-|>", mutation_scale=12, lw=1.2,
                                 color=TEXT_2, connectionstyle="arc3,rad=0.25"))
    ax.text(6.0, 2.78, "a) koşulsuz", fontsize=8, color=TEXT_2, ha="center",
            bbox=dict(fc=SURFACE, ec="none", pad=1.0))
    finish(fig, path, "Kilitli periyodik doğrulama sevkiyatı (adım 17)",
           "Doğrulama görevleri kuyruğa doğrudan atılmaz; Beat'in tetiklediği kilitli tur, acil hattın doluluğuna "
           "göre ne kadar sevk edileceğine karar verir. Son tarihi geçenler her koşulda sevk edilir.",
           "Kod: app/tasks/verification.py (dispatch_verifications), app/tasks/celery_app.py (beat_schedule), "
           "app/tasks/celery_tasks.py · " + cond)


# ------------------------------------------------------------------ yardımcılar
def _valid(df):
    return df[df.valid] if "valid" in df else df


def _first_valid_runs(rep) -> dict:
    """Zaman serisi için koşul başına ilk geçerli koşum (sıra ABC'nin ilk yarısı)."""
    out = {}
    for m in rep["conditions"]["runs"]:
        if m.get("valid", True) and m["condition"] not in out:
            out[m["condition"]] = m["run"]
    return out


def _shade_peaks(ax, profile):
    t = 0.0
    for p in profile:
        if p["phase"] == "tepe":
            ax.axvspan(t, t + p["seconds"], color=GRID_SHADE, lw=0, zorder=0)
        t += p["seconds"]


GRID_SHADE = "#f0efeb"


def _pct(v, q):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    return float(np.percentile(v, q)) if len(v) else float("nan")


def _ms(v):
    """Süreyi okunur biçimde: < 1 sn ms, değilse sn."""
    return f"{tr(v, 2)} ms" if v < 10 else (f"{tr(v, 0)} ms" if v < 1000 else f"{tr(v / 1000, 2)} sn")


def _phase_cpu(S, profile) -> pd.DataFrame:
    """Anlık görüntüleri tepe/durgun dönemine ayırır; koşul × dönem başına rol CPU ortalaması."""
    edges, t = [], 0.0
    for q in profile:
        edges.append((t, t + q["seconds"], q["phase"]))
        t += q["seconds"]
    phase = pd.Series("durgun", index=S.index)
    for a, b, k in edges:
        phase[(S.t >= a) & (S.t < b)] = k
    X = S.assign(phase=phase)
    rest = [c for c in ("cpu_dispatch1", "cpu_beat", "cpu_redis_cache") if c in X]
    X["other_roles"] = X[rest].sum(axis=1)
    cols = ["cpu_urgent1", "cpu_verify1", "cpu_api_istemci", "cpu_redis_broker", "other_roles"]
    return X.groupby(["condition", "phase"])[cols].mean()


def _tot(ph, k, phase="tepe") -> float:
    return float(ph.loc[(k, phase)].sum())


def _other_cpu(S):
    from benchmark.dispatch_check import other_cpu
    return other_cpu(S)


# ------------------------------------------------------------------ ana üretici
def step17() -> list:
    apply_style()
    d = step_dirs(STEP17)
    rep, R_all, S_all, T_all, L = load17(d)
    R, S, T = _valid(R_all), _valid(S_all), _valid(T_all)
    c = rep["conditions"]
    cond = cond17(rep)
    deadline = c["max_verification_delay_seconds_measured"]
    from benchmark.report_style import src_note
    src = src_note(STEP17, "step17_requests.csv.gz, step17_snapshots.csv, step17_dispatch_ticks.csv")
    B = rep["by_condition"]
    out = []

    # F1 — akış şeması
    p = d["figures"] / "F1_akis_semasi.png"
    flow17(p, cond)
    out.append(p)

    # F2 — zaman serisi: yük, acil kuyruk, bekleyen doğrulama (koşul başına ilk geçerli koşum)
    runs = _first_valid_runs(rep)
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), sharex=True)
    total = sum(x["seconds"] for x in c["profile"])
    r0 = R[(R.condition == "geri_basinc_acik") & (R.run == runs["geri_basinc_acik"])]
    sec = np.floor(r0.sent_t).astype(int)
    rate = r0.groupby(sec).size().reindex(range(int(total) + 1), fill_value=0)
    served = r0[r0.served].groupby(sec[r0.served]).size().reindex(rate.index, fill_value=0)
    axes[0].fill_between(rate.index, 0, rate.values, step="post", color=SERIES[1], alpha=0.35, lw=0,
                         label="Acil kuyruğa giden (sunulamayan)")
    axes[0].fill_between(served.index, 0, served.values, step="post", color=SERIES[0], alpha=0.6, lw=0,
                         label="Ön açıklama sunulan (→ doğrulama)")
    axes[0].set_ylabel("İstek / sn")
    axes[0].legend(loc="upper right", ncol=2)
    axes[0].set_title("Gelen yük (üç koşulda aynı zaman çizelgesi)", loc="left", fontsize=10)
    for k in COND_ORDER:
        sn = S[(S.condition == k) & (S.run == runs[k])]
        axes[1].plot(sn.t, sn.urgent_depth, color=COND_COLOR[k], lw=1.5, label=COND_SHORT[k])
        if k != "dogrulama_kapali":
            axes[2].plot(sn.t, sn.pending, color=COND_COLOR[k], lw=1.5, label=COND_SHORT[k])
    axes[1].axhline(rep["conditions"]["urgent_depth_threshold_system"], color=NEUTRAL, ls="--", lw=1)
    axes[1].text(total * 0.995, rep["conditions"]["urgent_depth_threshold_system"],
                 f"geri basınç eşiği ({c['urgent_depth_threshold_system']})", ha="right", va="bottom", fontsize=8,
                 color=TEXT_2)
    axes[1].set_ylabel("Acil kuyruk derinliği")
    axes[1].legend(loc="upper left")
    axes[1].set_title("Acil hat: tepede birikiyor, durgunda boşalıyor", loc="left", fontsize=10)
    axes[2].set_ylabel("Bekleyen doğrulama\n(sıralı küme)")
    axes[2].legend(loc="upper left")
    axes[2].set_title("Doğrulama: geri basınç açıkken tepede bekletilir, durgunda yetişir", loc="left", fontsize=10)
    tk = T[(T.condition == "geri_basinc_acik") & (T.run == runs["geri_basinc_acik"])]
    bp = tk[tk.backpressure == 1]
    axes[2].scatter(bp.t, np.zeros(len(bp)), marker="|", s=60, color=SERIES[0], zorder=3,
                    label="geri basınçlı tur (sistem)")
    axes[2].legend(loc="upper left")
    axes[2].set_xlabel("Zaman (sn)")
    for ax in axes:
        _shade_peaks(ax, c["profile"])
        tr_axis(ax, "y")
        ax.set_xlim(0, total + 5)
    p = d["figures"] / "F2_zaman_serisi.png"
    finish(fig, p, "Tepe/durgunluk yükünde sevkiyat: geri basınç doğrulamayı durgun döneme kaydırıyor",
           "Gri bantlar tepe dönemleri · koşul başına ilk geçerli koşum · " + cond, src)
    out.append(p)

    # F3 — acil hat: açıklamanın hazır olması (sunulamayan istekler)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    for k in COND_ORDER:
        v = np.sort(R[(R.condition == k) & ~R.served].urgent_ready_ms.dropna().values) / 1000
        ax.plot(v, np.arange(1, len(v) + 1) / len(v), color=COND_COLOR[k], lw=1.8,
                label=f"{COND_SHORT[k]} (p95 {tr(_pct(v, 95), 2)} sn)")
    ax.set_xscale("log")
    ax.set_xlabel("Açıklamanın hazır olması, acil hat (sn, log)")
    ax.set_ylabel("Birikimli oran")
    tr_axis(ax, "y")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr(v, 3).rstrip("0").rstrip(",")))
    ax.legend(loc="lower right")
    ax.set_title("Bütün geçerli koşumlar birlikte", loc="left", fontsize=10)
    ax = axes[1]
    for i, k in enumerate(COND_ORDER):
        rr = [b for b in rep["by_run"] if b["condition"] == k and b.get("valid", True)]
        ys = [b["urgent_ready_tepe_p95"] / 1000 for b in rr]
        ax.scatter([i] * len(ys), ys, s=60, color=COND_COLOR[k], zorder=3)
        for n, y in enumerate(sorted(ys)):
            ax.text(i + (0.1 if n % 2 == 0 else -0.1), y, tr(y, 2), va="center", fontsize=8,
                    ha="left" if n % 2 == 0 else "right")
    ax.set_xticks(range(3), [COND_LABEL[k] for k in COND_ORDER], fontsize=8.5)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(0, max(b["urgent_ready_tepe_p95"] for b in rep["by_run"] if b.get("valid", True)) / 1000 * 1.25)
    ax.set_ylabel("Tepede p95 (sn)")
    ax.set_title("Koşum başına tepe p95 (tekrarlar)", loc="left", fontsize=10)
    tr_axis(ax, "y")
    p = d["figures"] / "F3_acil_hat.png"
    finish(fig, p, "Acil hat doğrulama yükünden ne kadar etkileniyor? (spec: urgent_p95 açık ↔ kapalı)", cond, src)
    out.append(p)

    # F4 — ilk yanıt (bütün istekler)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    pcts = [50, 95, 99]
    for j, k in enumerate(COND_ORDER):
        v = R[R.condition == k].first_response_ms
        q = [_pct(v, x) for x in pcts]
        xs = np.arange(len(pcts)) + (j - 1) * 0.22
        ax.scatter(xs, q, s=70, color=COND_COLOR[k], label=COND_SHORT[k], zorder=3)
        for xx, qq in zip(xs, q):
            ax.text(xx, qq * 1.04 + 0.05, tr(qq, 2), ha="center", fontsize=8)
    ax.set_xticks(range(len(pcts)), [f"p{x}" for x in pcts])
    ax.set_ylabel("İlk yanıt (ms)")
    ax.set_ylim(0, max(_pct(R[R.condition == k].first_response_ms, 99) for k in COND_ORDER) * 1.3)
    tr_axis(ax)
    ax.legend(loc="upper left")
    p = d["figures"] / "F4_ilk_yanit.png"
    finish(fig, p, "İlk yanıt: kuyruk birikimi kullanıcının kararı alma süresine yansımıyor", cond,
           src + " · süreç içi servis, HTTP hariç")
    out.append(p)

    # F5 — doğrulama gecikmesi ve son tarih
    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    for k in ("geri_basinc_acik", "geri_basinc_kapali"):
        v = np.sort(R[(R.condition == k) & R.served].verification_lag_s.dropna().values)
        share = 100 * B[k]["verification"]["within_deadline_share"]
        ax.plot(v, np.arange(1, len(v) + 1) / len(v), color=COND_COLOR[k], lw=1.8,
                label=f"{COND_SHORT[k]}: p50 {tr(_pct(v, 50), 1)} sn, p99 {tr(_pct(v, 99), 1)} sn, "
                      f"son tarih içinde %{tr(share)}")
    ax.axvline(deadline, color=NEUTRAL, ls="--", lw=1.2)
    ax.text(deadline, 0.04, f" ölçüm son tarihi {deadline} sn\n (sistemde 24 sa)", fontsize=8, color=TEXT_2)
    ax.set_xlabel("Doğrulama gecikmesi: kayıt yazılması → doğrulamanın bitmesi (sn)")
    ax.set_ylabel("Birikimli oran")
    ax.set_xlim(0, max(deadline * 1.15, _pct(R[R.served].verification_lag_s, 100) * 1.05))
    tr_axis(ax, "x")
    tr_axis(ax, "y")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1)
    p = d["figures"] / "F5_dogrulama_gecikmesi.png"
    finish(fig, p, "Doğrulama gecikmesi: geri basınç bekletiyor ama son tarihin altında kalıyor", cond, src)
    out.append(p)

    # F6 — CPU: rol başına (çekirdek %'si) ve dış yük
    roles = [r for r in ("urgent1", "verify1", "api_istemci", "redis_broker", "redis_cache", "dispatch1", "beat")
             if f"cpu_{r}" in S]
    labels = {**ROLE_LABEL, "redis_broker": "Redis (broker)", "redis_cache": "Redis (cache)"}
    fig, ax = plt.subplots(figsize=(10, 4.6))
    y = np.arange(len(roles))[::-1]
    h = 0.26
    for j, k in enumerate(COND_ORDER):
        vals = [B[k]["cpu_mean_percent"].get(r, 0) for r in roles]
        ax.barh(y + (1 - j) * h, vals, h, color=COND_COLOR[k], label=COND_SHORT[k], edgecolor="white")
        for yy, v in zip(y + (1 - j) * h, vals):
            ax.text(v + 0.8, yy, tr(v), va="center", fontsize=7.5)
    ax.set_yticks(y, [labels.get(r, r) for r in roles])
    ax.set_xlabel("Ortalama CPU (bir çekirdeğin %'si, yük + boşalma süresi)")
    ax.grid(axis="y", visible=False)
    tr_axis(ax, "x")
    ax.legend(loc="lower right")
    p = d["figures"] / "F6_cpu.png"
    finish(fig, p, "Rol başına CPU: doğrulama işi ayrı bir worker'da yürüyor",
           cond + " · sistem genelinde bizim dışımızdaki yük: " + ", ".join(
               f"{COND_SHORT[k]} %{tr(B[k]['cpu_other_mean_percent'])}" for k in COND_ORDER), src)
    out.append(p)

    # F7 — kilit deneyi
    fig, ax = plt.subplots(figsize=(8, 4.0))
    for i, (locked, name) in enumerate(((False, "Kilitsiz (aynı mantık)"), (True, "Kilitli (sistem)"))):
        g = L[L.locked == locked]
        ax.bar(i, g.duplicates.mean(), 0.55, color=[SERIES[1], SERIES[0]][i], edgecolor="white")
        ax.scatter(np.full(len(g), i) + np.linspace(-0.15, 0.15, len(g)), g.duplicates, s=14, color=TEXT, zorder=3)
        ax.text(i, g.duplicates.mean() + max(L.duplicates.max(), 1) * 0.08,
                f"{tr_int(int(g.duplicates.mean()))} çift kayıt / deneme\n{int((g.duplicates > 0).sum())} / {len(g)} denemede",
                ha="center", fontsize=9)
    ax.set_xticks([0, 1], ["Kilitsiz (aynı mantık)", "Kilitli (sistem)"])
    ax.set_ylabel("İki kez sevk edilen kayıt (deneme başına)")
    ax.set_ylim(0, max(L.duplicates.max(), 1) * 1.35)
    tr_axis(ax)
    lc = c["lock_experiment"]
    p = d["figures"] / "F7_kilit.png"
    finish(fig, p, "Kilit çift sevkiyatı tamamen önlüyor",
           f"{lc['dispatchers']} eşzamanlı sevkiyatçı, {tr_int(lc['pending'])} bekleyen kayıt, {lc['trials']} deneme; "
           "gerçek Celery gönderimi (dinlenmeyen kuyruğa) · spec testi: test_dispatch_lock_prevents_double_processing", "Kaynak: data/step17_lock_check.csv")
    out.append(p)

    # F8–F9 yalnızca aşırı yük senaryosunun verisi varsa (yerel ilk ölçüm; Docker'da koşulmadı, adım 21)
    if (d["data"] / "step17_overload.json").exists():
        # F8 — aşırı yük senaryosu (ilk ölçüm): son tarih güvencesi
        orep, oR, oS, oT, _ = load17(d, overload=True)
        oc = orep["conditions"]
        odl = oc["max_verification_delay_seconds_measured"]
        fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
        run1 = next(m["run"] for m in oc["runs"] if m["condition"] == "geri_basinc_acik")
        sn = oS[(oS.condition == "geri_basinc_acik") & (oS.run == run1)]
        ax = axes[0]
        ax.plot(sn.t, sn.urgent_depth, color=SERIES[1], lw=1.5, label="Acil kuyruk derinliği")
        ax.plot(sn.t, sn.pending, color=SERIES[0], lw=1.5, label="Bekleyen doğrulama")
        _shade_peaks(ax, oc["profile"])
        ax.set_xlabel("Zaman (sn)")
        ax.set_ylabel("Kayıt / görev")
        ax.set_ylim(0, max(sn.urgent_depth.max(), sn.pending.max()) * 1.3)
        ax.legend(loc="upper center", ncol=2)
        ax.set_title("Geri basınç açık, ilk koşum", loc="left", fontsize=10)
        tr_axis(ax)
        ax = axes[1]
        v = oR[(oR.condition == "geri_basinc_acik") & oR.served]
        ov = orep["by_condition"]["geri_basinc_acik"]["verification"]
        ax.hist(v.verification_lag_s.dropna(), bins=40, color=SERIES[0], edgecolor="white")
        ax.axvline(odl, color=NEUTRAL, ls="--", lw=1.2)
        ax.text(odl, ax.get_ylim()[1] * 0.92, f" son tarih {odl} sn", fontsize=8, color=TEXT_2)
        ax.set_xlabel("Doğrulama gecikmesi (sn)")
        ax.set_ylabel("Başvuru")
        ax.set_title(f"%{tr(100 * ov['overdue_dispatched_share'])} son tarihte koşulsuz sevk edildi;\n"
                     f"hepsi doğrulandı, en uzun {tr(ov['lag_s']['max'], 1)} sn", loc="left", fontsize=10)
        tr_axis(ax)
        tr_axis(ax, "x")
        oprof = " → ".join(f"{q['seconds']} sn × {q['rate_per_s']}/sn" for q in oc["profile"])
        p = d["figures"] / "F8_asiri_yuk_son_tarih.png"
        finish(fig, p, "Aşırı yükte son tarih güvencesi: hiçbir doğrulama kaybolmuyor, en geç son tarih + bir tur",
               f"İlk ölçüm (aşırı yük senaryosu): profil {oprof}; tepede acil hatta gelen iş ~382/sn, tek worker "
               f"kapasitesi ~300/sn · son tarih {odl} sn · yalnızca son tarih güvencesi için; koşul karşılaştırmasında "
               "kullanılmaz (dış arka plan yükü koşumlar arasında farklı)",
               "Kaynak: data/step17_overload_snapshots.csv, step17_overload_requests.csv.gz")
        out.append(p)

        # F9 — arka plan yükü: ilk ölçüm ↔ yeni ölçüm (neden tekrarlandı?)
        fig, ax = plt.subplots(figsize=(10, 4.2))
        old = orep["by_run"]
        new = rep["by_run"]
        xo = np.arange(len(old))
        xn = np.arange(len(new)) + len(old) + 1
        ax.bar(xo, [b["other_cpu_mean"] for b in old], 0.6, color=NEUTRAL, label="İlk ölçüm (aşırı yük senaryosu)")
        ax.bar(xn, [b["other_cpu_mean"] for b in new], 0.6,
               color=[SERIES[0] if b.get("valid", True) else SERIES[1] for b in new], label="Yeni ölçüm")
        ax.axhline(c["background_control"]["run_other_cpu_max_percent"], color=TEXT_2, ls="--", lw=1)
        ax.text(xn[-1] + 0.4, c["background_control"]["run_other_cpu_max_percent"], " geçerlilik sınırı",
                va="bottom", ha="right", fontsize=8, color=TEXT_2)
        short = {"dogrulama_kapali": "kapalı", "geri_basinc_acik": "GB açık", "geri_basinc_kapali": "GB kapalı"}
        ax.set_xticks(list(xo) + list(xn), [short[b["condition"]] + f"\n#{b['run']}" for b in old + new], fontsize=7.5)
        for xx, b in zip(list(xo) + list(xn), old + new):
            ax.text(xx, b["other_cpu_mean"] + 0.8, tr(b["other_cpu_mean"]), ha="center", fontsize=7.5)
        ax.set_ylabel("Bizim dışımızdaki CPU\n(sistemin %'si, ortalama)")
        ax.grid(axis="x", visible=False)
        tr_axis(ax)
        from matplotlib.patches import Patch
        handles = [Patch(color=NEUTRAL, label="İlk ölçüm (Redis CPU'su ayrı izlenmedi → içinde)"),
                   Patch(color=SERIES[0], label="Yeni ölçüm, geçerli")]
        if any(not b.get("valid", True) for b in new):
            handles.append(Patch(color=SERIES[1], label="Yeni ölçüm, geçersiz (tekrarlandı)"))
        ax.set_ylim(0, max(b["other_cpu_mean"] for b in old + new) * 1.25)
        ax.legend(handles=handles, loc="upper right")
        p = d["figures"] / "F9_arka_plan_yuku.png"
        finish(fig, p, "Ölçüm neden tekrarlandı? Koşumlar aynı arka plan yüküyle ölçülmeliydi",
               "GB = geri basınç. Sistem CPU'su − (worker'lar, Beat, API+istemci, Redis) / çekirdek sayısı. Yeni ölçümde "
               f"her koşumdan önce {c['background_control']['cooldown_s']} sn soğuma ve boşta CPU ≤ "
               f"%{tr(c['background_control']['idle_max_percent'], 0)} beklendi",
               "Kaynak: data/step17_overload.json, step17_dispatch.json (by_run)")
        out.append(p)

    # F10 — yük kaydırma: tepe ↔ durgun dönemde CPU (rol başına, yığılmış)
    ph = _phase_cpu(S, c["profile"])
    stack = [("cpu_urgent1", "Acil worker", SERIES[1]), ("cpu_verify1", "Doğrulama worker'ı", SERIES[0]),
             ("cpu_api_istemci", "API + istemci", NEUTRAL), ("cpu_redis_broker", "Redis (broker)", "#b9b8b2"),
             ("other_roles", "Sevkiyat + Beat + cache", "#dddcd6")]
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    xs, labels = [], []
    for i, k in enumerate(COND_ORDER):
        for j, phase in enumerate(("tepe", "durgun")):
            x = i * 2.6 + j * 1.05
            row = ph.loc[(k, phase)]
            bottom = 0.0
            for col, name, color in stack:
                v = float(row[col])
                ax.bar(x, v, 0.9, bottom=bottom, color=color, edgecolor="white", lw=0.8,
                       label=name if (i == 0 and j == 0) else None)
                if col == "cpu_verify1" and v >= 3:
                    ax.text(x, bottom + v / 2, tr(v, 0), ha="center", va="center", fontsize=8, color="white")
                bottom += v
            ax.text(x, bottom + 3, tr(bottom, 0), ha="center", fontsize=8.5, fontweight="bold")
            xs.append(x)
            labels.append(f"{'Tepe' if phase == 'tepe' else 'Durgun'}")
    for i, k in enumerate(COND_ORDER):
        ax.text(i * 2.6 + 0.525, -0.16, COND_LABEL[k].replace("\n", " "), transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=8.5, color=TEXT)
    ax.set_xticks(xs, labels, fontsize=8.5)
    ax.set_ylabel("Ortalama CPU (çekirdek %'si, toplam)")
    ax.set_ylim(0, float(ph[[c_ for c_, _, _ in stack]].sum(axis=1).max()) * 1.18)
    ax.grid(axis="x", visible=False)
    tr_axis(ax)
    ax.legend(loc="upper left", ncol=3, fontsize=8)
    p = d["figures"] / "F10_yuk_kaydirma_cpu.png"
    finish(fig, p, "Yük kaydırma: geri basınç doğrulama CPU'sunu tepeden durgun döneme taşıyor",
           "Bizim süreçlerimizin tepe ve durgun dönemdeki ortalama CPU'su (100 = bir çekirdek); çubuk içindeki sayı "
           "doğrulama worker'ının payı · " + cond, "Kaynak: data/step17_snapshots.csv (geçerli koşumlar)")
    out.append(p)

    # ---------------------------------------------------------------- tablolar
    rows = []
    for k in COND_ORDER:
        b = B[k]
        u = b["urgent_ready_ms"]["tepe"]
        rows.append([COND_SHORT[k], f"{tr(b['first_response_ms']['all']['p50'], 2)} / {tr(b['first_response_ms']['all']['p99'], 2)}",
                     f"{_ms(u['p50'])} / {_ms(u['p95'])} / {_ms(u['p99'])}",
                     tr_int(b["max_urgent_depth"]), tr(b["urgent_treeshap_ms"]["p50"], 2),
                     f"{tr(b['achieved_rate']['tepe'], 0)}", tr(b["cpu_other_mean_percent"])])
    out += table(rows, ["Koşul", "İlk yanıt\np50 / p99 (ms)", "Acil hat, tepe: hazır olma\np50 / p95 / p99",
                        "En büyük acil\nkuyruk", "Acil TreeSHAP\np50 (ms)", "Ulaşılan tepe\nhızı (istek/sn)",
                        "Dış CPU\n(sistem %)"], d, "T1_kosul_ozeti",
                 "Adım 17 — koşul özeti (geçerli koşumlar birlikte)", cond,
                 col_widths=[2.2, 1.4, 2.6, 1.2, 1.2, 1.3, 1.0], highlight_rows=[1])
    rows = []
    for k in ("geri_basinc_acik", "geri_basinc_kapali"):
        v, tk = B[k]["verification"], B[k]["ticks"]
        rows.append([COND_SHORT[k], tr_int(v["verified"]), f"{tr(v['lag_s']['p50'], 1)} / {tr(v['lag_s']['p95'], 1)} / "
                     f"{tr(v['lag_s']['p99'], 1)} / {tr(v['lag_s']['max'], 1)}",
                     f"%{tr(100 * v['within_deadline_share'])}", tr_int(tk["overdue_records"]),
                     f"{tr_int(tk['backpressure_ticks'])} / {tr_int(tk['n'])}", tr(v["mean_batch_size"], 0),
                     f"{tr(tk['duration_ms']['p50'], 1)} / {tr(tk['duration_ms']['p99'], 1)}", str(tk["lock_skipped"])])
    out += table(rows, ["Koşul", "Doğrulanan", "Gecikme p50 / p95 /\np99 / en büyük (sn)", "Son tarih\niçinde",
                        "Koşulsuz\nsevk", "Geri basınçlı\ntur / tur", "Ort. toplu\niş boyutu", "Tur süresi\np50 / p99 (ms)",
                        "Atlanan\ntur (kilit)"], d, "T2_sevkiyat_dogrulama",
                 "Sevkiyat ve doğrulama (spec §4.1: verification_lag, % within SLA, overdue_dispatch_count)", cond,
                 col_widths=[2.2, 1.0, 2.0, 0.9, 0.9, 1.2, 1.0, 1.3, 0.9])
    rows = [[str(b["run"]), COND_SHORT[b["condition"]], "evet" if b.get("valid", True) else "HAYIR",
             tr(b["other_cpu_mean"]), tr(b["first_response_p50"], 2), _ms(b["urgent_ready_tepe_p50"]),
             _ms(b["urgent_ready_tepe_p95"]), tr_int(b["max_urgent_depth"]), tr(b["lateness_mean_ms"], 1),
             "—" if b["verification_lag_p50"] is None else tr(b["verification_lag_p50"], 1)] for b in rep["by_run"]]
    out += table(rows, ["#", "Koşul", "Geçerli", "Dış CPU\n(%)", "İlk yanıt\np50 (ms)", "Acil, tepe\np50",
                        "Acil, tepe\np95", "En büyük\nacil kuyruk", "İstemci gecikmesi\nort. (ms)", "Doğrulama\np50 (sn)"],
                 d, "T3_kosumlar", "Koşum başına sonuçlar (sıra etkisi ve tekrarlanabilirlik)", cond,
                 col_widths=[0.4, 2.2, 0.8, 0.8, 0.9, 1.0, 1.0, 1.0, 1.4, 1.0],
                 align=["left", "left", "left"] + ["right"] * 7)
    lk = rep["lock"]
    out += table([[name, str(lk[key]["trials"]), str(lk[key]["trials_with_duplicates"]),
                   tr_int(int(lk[key]["duplicates_mean"])), tr_int(lk[key]["duplicates_max"]),
                   "evet" if lk[key]["all_records_dispatched"] else "hayır", "evet" if lk[key]["exactly_once"] else "hayır"]
                  for key, name in (("kilitsiz", "Kilitsiz (aynı mantık)"), ("kilitli", "Kilitli (sistem)"))],
                 ["Sevkiyat", "Deneme", "Çift işlenen\ndeneme", "Ort. çift\nkayıt", "En çok\nçift kayıt",
                  "Her kayıt\nsevk edildi", "Tam bir kez"], d, "T4_kilit",
                 "Kilit deneyi: 4 eşzamanlı sevkiyatçı, 2.000 kayıt",
                 "Gerçek Celery gönderimi, dinlenmeyen bir kuyruğa; kayıt kaybı yok, kilitsizde aynı kayıt birden çok kez gidiyor",
                 col_widths=[2.0, 0.8, 1.1, 1.0, 1.0, 1.1, 1.0], align=["left"] + ["right"] * 6)
    if (d["data"] / "step17_overload.json").exists():     # T5 yalnızca aşırı yük verisi varsa (adım 21)
        ob = orep["by_condition"]
        rows = []
        for k in COND_ORDER:
            b = ob[k]
            v = b.get("verification")
            rows.append([COND_SHORT[k], _ms(b["urgent_ready_ms"]["tepe"]["p50"]), tr_int(b["max_urgent_depth"]),
                         "—" if v is None else f"{tr(v['lag_s']['p50'], 1)} / {tr(v['lag_s']['max'], 1)}",
                         "—" if v is None else f"%{tr(100 * v['within_deadline_share'])}",
                         "—" if v is None else f"%{tr(100 * v['overdue_dispatched_share'])}",
                         "—" if v is None else f"{tr_int(v['verified'])} / {tr_int(v['verified'] + v['not_verified'])}",
                         tr_int(int(round(b['lateness_ms']['all']['mean']))), tr(b["cpu_other_mean_percent"])])
        out += table(rows, ["Koşul", "Acil, tepe\np50", "En büyük\nacil kuyruk", "Doğrulama gecikmesi\np50 / en büyük (sn)",
                            "Son tarih\niçinde", "Son tarihte\nkoşulsuz", "Doğrulanan /\nsunulan", "İstemci gecikmesi\nort. (ms)",
                            "Dış CPU\n(%)"], d, "T5_asiri_yuk_senaryosu",
                     f"Aşırı yük senaryosu (ilk ölçüm; son tarih {odl} sn)",
                     "Yalnızca son tarih güvencesinin kanıtı. Koşullar arası fark yorumlanmaz: dış arka plan yükü koşumlar "
                     "arasında %10–43, istemci bazı koşumlarda takvimin ~1 sn gerisinde.",
                     col_widths=[2.2, 1.0, 1.0, 1.7, 0.9, 1.0, 1.2, 1.3, 0.8])
    out += table(STEP17_DECISIONS, ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T6_kararlar",
                 "Adım 17 kararları (ILERLEME.md → K21)", col_widths=[2.3, 2.6, 3.6], align=["left"] * 3)
    out += table(STEP17_BUGS, ["Hata", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T7_hata_kaydi",
                 "Adım 17'de bulunan ve düzeltilen hatalar", col_widths=[2.8, 2.1, 2.0, 2.3], align=["left"] * 4)
    a, k_ = B["geri_basinc_acik"], B["dogrulama_kapali"]
    gk = B["geri_basinc_kapali"]
    out += table([
        ["urgent_p95 (doğrulama açık ↔ kapalı)", "Fark ihmal edilebilir",
         f"Tepe p95: kapalı {_ms(k_['urgent_ready_ms']['tepe']['p95'])} · açık+GB {_ms(a['urgent_ready_ms']['tepe']['p95'])} · "
         f"açık, GB yok {_ms(gk['urgent_ready_ms']['tepe']['p95'])}"],
        ["verification_lag dağılımı", "Çoğunluk son tarihin çok altında",
         f"p50 {tr(a['verification']['lag_s']['p50'], 1)} sn, p99 {tr(a['verification']['lag_s']['p99'], 1)} sn "
         f"(ölçüm son tarihi {deadline} sn)"],
        ["% verified within SLA", "~%100", f"%{tr(100 * a['verification']['within_deadline_share'])}"],
        ["overdue_dispatch_count", "Yüksekse kapasite yetersiz",
         f"{tr_int(a['ticks']['overdue_records'])}" + (
             f" (aşırı yük senaryosunda %{tr(100 * ob['geri_basinc_acik']['verification']['overdue_dispatched_share'])})"
             if (d["data"] / "step17_overload.json").exists() else "")],
        ["batch_speedup", "Toplu < tekil", "1,51× (adım 16 ölçümü; T4_maliyet)"],
        ["Tepe CPU (yük kaydırma, spec §7 madde 9)", "Doğrulama tepede CPU almamalı",
         "Tepede toplam: kapalı " + tr(_tot(ph, "dogrulama_kapali"), 0) + " · açık+GB " + tr(_tot(ph, "geri_basinc_acik"), 0)
         + " · açık, GB yok " + tr(_tot(ph, "geri_basinc_kapali"), 0) + " (çekirdek %'si)"],
    ], ["Spec §4.1 ölçütü", "Spec beklentisi", "Ölçülen (geri basınç açık = sistem)"], d, "T8_spec_olcutleri",
        "Spec'in bu mimari için tanımladığı ölçütler ve sonuçlar", cond, col_widths=[2.6, 2.2, 4.6], align=["left"] * 3)
    _readme17(d, rep)
    from benchmark.generate_reports import _results_index
    _results_index()
    return out


def _readme17(d, rep):
    txt = f"""# Adım 17 — Kilitli periyodik doğrulama sevkiyatı (Beat, geri basınç, son tarih): rapor çıktıları

Üretim: `.venv/bin/python -m benchmark.dispatch_check` (ölçüm + bu çıktılar, ~30 dk; `FASTXAI_CAFFEINATED=1 caffeinate -dimu` ile) ya da yalnızca görseller
için `.venv/bin/python -m benchmark.generate_reports step17`. Koşullar: {cond17(rep)}.
Ayrıntılı anlatım (geri basınç kavramı dahil): [step17_results.md](../../mdDosyalari/step17_results.md);
kısa rapor: [ILERLEME.md → Adım 17](../../mdDosyalari/ILERLEME.md), kararlar: K21.

Üç koşul aynı istek dizisi ve zaman çizelgesiyle koşuldu: **doğrulama kapalı** (acil hattın referansı),
**geri basınç açık** (sistemin kendisi), **geri basınç kapalı** (ablation: acil kuyruk ne kadar derin olursa olsun
taze doğrulama sevk edilir). Her koşul iki kez, ters sırayla (ABC, CBA); her koşumdan önce soğuma ve arka plan
yükü denetimi, dış yükü yüksek koşum geçersiz sayılıp tekrarlandı.

## Grafikler (`figures/`)

| Dosya | Ne gösteriyor | Raporda |
|---|---|---|
| `F1_akis_semasi.png` | Beat → kilitli sevkiyat turu → son tarih / geri basınç / taze parti → doğrulama kuyruğu | Yöntem / mimari |
| `F2_zaman_serisi.png` | Gelen yük, acil kuyruk derinliği ve bekleyen doğrulamalar zaman içinde; geri basınçlı turlar | Bulgular: yük kaydırma |
| `F3_acil_hat.png` | Sunulamayan isteklerde açıklamanın hazır olması (birikimli dağılım) ve koşum başına tepe p95 | Spec: urgent_p95 açık ↔ kapalı |
| `F4_ilk_yanit.png` | Koşullara göre ilk yanıt p50 / p95 / p99 | İlk yanıt kuyruktan bağımsız |
| `F5_dogrulama_gecikmesi.png` | Doğrulama gecikmesinin dağılımı, son tarih çizgisi | Spec: verification_lag, % within SLA |
| `F6_cpu.png` | Rol başına ortalama CPU; dış yük | Kaynak kullanımı |
| `F7_kilit.png` | Kilitli ↔ kilitsiz eşzamanlı sevkiyatta çift sevk edilen kayıt | Spec testi: çift işleme yok |
| `F8_asiri_yuk_son_tarih.png` | İlk ölçüm (aşırı yük): acil kuyruk boşalmıyor, doğrulamalar son tarihte koşulsuz sevk ediliyor | Son tarih güvencesi |
| `F9_arka_plan_yuku.png` | Koşum başına bizim dışımızdaki CPU: ilk ölçüm ↔ yeni ölçüm | Yöntem: neden tekrarlandı |
| `F10_yuk_kaydirma_cpu.png` | Tepe ↔ durgun dönemde rol başına CPU: doğrulama işinin zamanda kayması | Bulgular: yük kaydırma, tepe CPU |

## Tablolar (`tables/`, her biri PNG + Markdown)

| Dosya | İçerik |
|---|---|
| `T1_kosul_ozeti` | Koşul → ilk yanıt, acil hat (tepe), en büyük kuyruk, TreeSHAP, ulaşılan hız, dış CPU |
| `T2_sevkiyat_dogrulama` | Doğrulama gecikmesi, son tarih içi oran, koşulsuz sevk, geri basınçlı turlar, toplu iş boyutu, tur süresi |
| `T3_kosumlar` | Her koşum: geçerlilik, dış CPU, gecikmeler, istemci gecikmesi |
| `T4_kilit` | Kilit deneyi |
| `T5_asiri_yuk_senaryosu` | İlk ölçümün özeti (yalnızca son tarih güvencesi için) |
| `T6_kararlar` | Adım 17'nin kararları (soru → karar → gerekçe) |
| `T7_hata_kaydi` | Bulunan ve düzeltilen hatalar |
| `T8_spec_olcutleri` | Spec §4.1'in ölçütleri: beklenti ↔ ölçülen |

## Veri (`data/`)

| Dosya | İçerik |
|---|---|
| `step17_requests.csv.gz` | Her istek (koşul, koşum, geçerlilik): ilk yanıt, yol, acil hatta hazır olma / kuyruk / TreeSHAP, doğrulama gecikmesi, sevkiyat beklemesi, toplu iş boyutu |
| `step17_snapshots.csv` | 0,25 sn'de bir: acil / doğrulama kuyruğu, bekleyen doğrulama, rol başına ve sistem CPU'su |
| `step17_dispatch_ticks.csv` | Her sevkiyat turu: kilit, koşulsuz / taze sevk, derinlikler, geri basınç, boş yer, süre |
| `step17_lock_check.csv` | Kilit deneyinin her denemesi |
| `step17_dispatch.json` | Özet ve koşullar (profil, kısaltılan süreler, arka plan denetimi, koşum listesi, model sürümü, git commit) |
| `step17_overload_*` | İlk ölçüm (aşırı yük senaryosu), aynı biçimde; `step17_overload.json` içinde neden yalnızca son tarih için kullanıldığı yazılı |
"""
    (d["base"] / "README.md").write_text(txt, encoding="utf-8")
