"""Adım 21 rapor görselleri — YALNIZCA kayıtlı veriden (results/step21-docker/), ölçüm yapmaz (K19).

    .venv/bin/python -m benchmark.docker_compare          # karşılaştırma verisi (önce)
    .venv/bin/python -m benchmark.generate_reports step21

Üç kısım:
  1. Docker kolları: her adım klasörünün her kolunda o adımın kendi rapor fonksiyonu (adım 15–20) ayrı bir süreçte,
     FASTXAI_RESULTS_DIR + FASTXAI_RESULTS_ARM ile yeniden üretilir (koşul satırına ortam notu eklenir). Adım 14 ve
     13'ün kol çıktıları (rapor fonksiyonları yok / farklı veri bekliyor) burada üretilir.
  2. karsilastirma/: yerel ↔ Docker (aynı motor ve indeks), Docker içinde motor ve indeks farkı, parite ve platform
     belirlenimciliği, testler, koşullar (host CPU), Compose doğrulaması.
  3. step21-docker/README.md dizini.
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

from benchmark.report_style import (NEUTRAL, REPO_ROOT, SERIES, TEXT, TEXT_2, apply_style, finish, plt, table, tr,
                                    tr_axis, tr_int)

DOCK = REPO_ROOT / "results" / "step21-docker"
CMP = DOCK / "karsilastirma"
SRC = "Kaynak: results/step21-docker/karsilastirma/data/"
ARM_STEPS = {"step15_asenkron_mimari": "step15", "step16_iki_asamali_model": "step16", "step17_beat_sevkiyat": "step17",
             "step18_cpp_kdtree": "step18", "step19_motor_karsilastirma": "step19", "step20_esik_optimizasyonu": "step20"}
ENG = {"scipy": "scipy", "cpp_custom": "C++", "tum": "bütün motorlar"}
IDX = {"t015": "T = 0,15", "adim20": "adım 20", "kendisi": "kendisi kurar"}

STEP21_DECISIONS = [
    ["Motor × indeks birleşimi", "Eksen anlamlıysa 2×2", "Sistem süresi ölçenler 2×2; motorları kendi içinde\nkarşılaştıranlar 2 indeks; indeksini kuran 2 motor"],
    ["Ölçümlerin düzeni", "Ölçüm konteyneri", "Betikler yereldeki süreç düzeniyle; fark yalnızca ortam.\nCompose ayrıca, ağ üzerinden doğrulanır"],
    ["Model, indeks, veri", "Host'tan salt okunur + 1 denetim", "Aynı model ve indeks; boru hattı Linux'ta\nsıfırdan koşulup karşılaştırıldı"],
    ["Kaynak sınırları", "Sınırsız + 1 sınırlı (cpus = 4)", "Yerel ile karşılaştırılabilir; sınırın etkisi\nayrı bir koşumla"],
]
STEP21_BUGS = [      # ILERLEME.md → adım 21 raporu ile aynı
    ["Koşucu çıktıları kol klasörüne\nkoymuyordu (kol değişkeni içe\naktarmada sabitleniyordu)", "İlk 3 işten sonra\nçıktı ağacı kontrolü",
     "İki indeksin çevrimdışı sonucu\naynı dosyanın üstüne yazıldı", "step_dirs kolu her çağrıda okur;\ntest eklendi; plan baştan koşuldu"],
    ["Adım 17 rapor şablonu yalnızca\nyerelde olan aşırı yük verisini\nbekliyordu", "4 sevkiyat işi rc=1",
     "Ölçüm verisi tam; rapor\nadımı düştü", "Şablon veri yoksa o bölümü\natlar; kayda gerekçeli not"],
    ["Konteynerde 2 test düştü:\ngit yok; referans `x ** 2`\n(glibc pow) ↔ sistem `x * x`", "Docker'da test paketi",
     "Test kodu platforma bağlıydı;\nsistem kodu doğruydu", "Test git yoksa atlanır;\nreferans çarpmayla"],
    ["Compose istemcisi POST yanıtında\n'stage'i üst düzeyde arıyordu", "İlk Compose doğrulaması\n(KeyError)",
     "Hiçbir istek 'bekleyen'\nsayılmadı", "explanation.stage okunur;\nsunucu süreleri de kaydedilir"],
    ["Boru hattı denetimi, Linux modeli\nfarklı çıkınca config kapılarıyla\ndurdu", "İlk denetim koşumu (rc=1)",
     "Linux modelinin sistem\nsonucu alınamadı", "Çevrimdışı değerlendirme\no hattın kendi kapılarıyla"],
]


def arms(slug):
    base = DOCK / slug
    return sorted(str(p.parent.relative_to(base)) for p in base.rglob("data") if p.is_dir() and p.parent != base)


def _sub_env(arm):
    return dict(os.environ, FASTXAI_RESULTS_DIR=str(DOCK), FASTXAI_RESULTS_ARM=arm, MPLBACKEND="Agg")


def regenerate_arm_reports() -> list:
    """Adım 15–20'nin kol raporları: ayrı süreçte (RESULTS_DIR içe aktarmada okunur)."""
    out = []
    for slug, step in ARM_STEPS.items():
        for arm in arms(slug):
            d = DOCK / slug / arm / "data"
            if slug == "step15_asenkron_mimari" and arm != "tek_kol":
                wp = DOCK / slug / "tek_kol" / "data" / "step15_worker_pools.json"
                needed = ["step15_async_report_4w.json", "step15_async_report_1w.json", "step15_latency_breakdown.json",
                          "step15_warm_up.json"]
                if not all((d / f).exists() for f in needed) or not wp.exists():
                    continue
                shutil.copyfile(wp, d / "step15_worker_pools.json")       # tek kolda ölçüldü (havuz motor/indeksten bağımsız)
                (d / "provenance.json").write_text(json.dumps({"step15_worker_pools.json": {
                    "source": f"results/step21-docker/{slug}/tek_kol/data/step15_worker_pools.json",
                    "note": "worker havuzu karşılaştırması motor ve indeksten bağımsız; bir kez ölçüldü, rapor için kopya"}},
                    indent=2, ensure_ascii=False))
            elif slug == "step15_asenkron_mimari":
                continue                                                    # tek_kol yalnızca havuz verisi taşır
            if not any(d.iterdir()):
                continue
            r = subprocess.run([sys.executable, "-c", f"from benchmark.generate_reports import REPORTS; "
                                f"print('\\n'.join(map(str, REPORTS['{step}']())))"],
                               cwd=REPO_ROOT / "code", env=_sub_env(arm), capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"{slug}/{arm}: {r.stderr[-1500:]}")
            out += [REPO_ROOT / "code" / line for line in r.stdout.split() if line.endswith(".png")]
    return out


def _arm_dirs(slug, arm):
    base = DOCK / slug / arm
    d = {"base": base, "figures": base / "figures", "tables": base / "tables", "data": base / "data"}
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    return d


def step14_arm_outputs() -> list:
    """Adım 14'ün yerelde rapor klasörü yok (veri artifacts'ta kaldı); Docker kollarında küçük bir tablo + grafik."""
    out = []
    os.environ["FASTXAI_RESULTS_ARM"] = "x"            # env_note() koşul satırına ortamı eklesin
    for arm in arms("step14_api"):
        os.environ["FASTXAI_RESULTS_ARM"] = arm
        d = _arm_dirs("step14_api", arm)
        L = json.loads((d["data"] / "step14_api_latency.json").read_text())
        E = json.loads((d["data"] / "step14_api_examples.json").read_text())
        V = json.loads((d["data"] / "verification_cost.json").read_text())
        s, h = L["service_stages_ms"], L["http_total_ms"]
        rows = [["Servis (HTTP yok)", tr(s["served"]["total"]["p50"], 3), tr(s["computed"]["total"]["p50"], 3),
                 f"{tr(L['summary']['speedup_service_p50'], 2)}×"],
                ["HTTP (TestClient)", tr(h["served"]["p50"], 3), tr(h["computed"]["p50"], 3),
                 f"{tr(L['summary']['speedup_http_p50'], 2)}×"]]
        w = E["mixed_workload"]
        rows2 = [["Karışık iş yükü, ortalama (ms)", tr(w["fastxai_sync"]["mean_ms"], 3), tr(w["baseline_sync"]["mean_ms"], 3),
                  f"{tr(w['mean_speedup_sync'], 2)}×"]]
        out += table(rows + rows2, ["Düzey", "Ön açıklama\np50 (ms)", "TreeSHAP yolu /\nönbelleksiz (ms)", "Hızlanma"], d,
                     "T1_api_gecikme", f"Adım 14 ölçümü Docker'da: tek istek gecikmesi ({L['n_requests']} istek, yük yok)",
                     col_widths=[2.4, 1.3, 1.6, 1.0], align=["left"] + ["right"] * 3)
        rows = [[f"{tr(r['verification_rate'], 2)}", tr(r["total_cpu_vs_baseline"]["batch"], 3),
                 tr(r["total_cpu_vs_baseline"]["single"], 3), tr_int(r["undetected_critical_discrepancies"])] for r in V["rates"]]
        out += table(rows, ["Doğrulama oranı", "CPU / önbelleksiz\n(toplu)", "CPU / önbelleksiz\n(tekil)",
                            "Düzeltilmeden kalan\nkritik tutarsızlık"], d, "T2_dogrulama_maliyeti",
                     f"Doğrulama oranının CPU maliyeti ({V['n_requests']} test başvurusu, sunulan %{tr(100 * V['served_share'])})",
                     col_widths=[1.3, 1.5, 1.5, 1.8], align=["left"] + ["right"] * 3)
        fig, ax = plt.subplots(figsize=(8, 4))
        stages = ["preprocess", "predict", "cache", "treeshap"]
        for j, (path, lab) in enumerate((("served", "ön açıklama"), ("computed", "TreeSHAP yolu"))):
            left = 0
            for k, st in enumerate(stages):
                v = s[path].get(st, {}).get("p50", 0) if isinstance(s[path].get(st), dict) else 0
                ax.barh(j, v, left=left, color=[SERIES[0], SERIES[1], SERIES[2], NEUTRAL][k], edgecolor="white",
                        label=st if j == 1 else None)
                left += v
            ax.text(left + 0.03, j, tr(s[path]["total"]["p50"], 3) + " ms", va="center", fontsize=8.5)
        ax.set_yticks([0, 1], ["ön açıklama", "TreeSHAP yolu"])
        ax.set_xlabel("Aşama p50 (ms)")
        tr_axis(ax, "x")
        ax.legend(loc="lower right", fontsize=8)
        p = d["figures"] / "F1_asamalar.png"
        finish(fig, p, "Tek istekte aşamalar: ön açıklama ↔ senkron TreeSHAP", "servis düzeyi, HTTP yok",
               f"Kaynak: results/step21-docker/step14_api/{arm}/data/step14_api_latency.json")
        out.append(p)
    os.environ.pop("FASTXAI_RESULTS_ARM", None)
    return out


def step13_arm_outputs() -> list:
    out = []
    for arm in arms("step13_cevrimdisi_dogruluk"):
        os.environ["FASTXAI_RESULTS_ARM"] = arm
        d = _arm_dirs("step13_cevrimdisi_dogruluk", arm)
        r = json.loads((d["data"] / "step13_offline_eval.json").read_text())
        rows = [["hit", f"%{tr(100 * r['rates']['hit_rate'])}"], ["kapsam (sunulan)", f"%{tr(100 * r['rates']['served_rate'])}"],
                ["top-1 (sunulanlar)", f"%{tr(100 * r['served']['top1_match'])}"],
                ["kritik tutarsızlık", f"%{tr(100 * r['served']['critical_discrepancy_rate'])}"],
                ["top-3 örtüşme", tr(r["served"]["top3_overlap"], 3)], ["kosinüs", tr(r["served"]["cosine"], 3)]]
        out += table(rows, ["Gösterge (test)", "Değer"], d, "T1_ozet",
                     f"Çevrimdışı doğruluk Docker'da (test, {tr_int(r['n_queries'])} başvuru); yerel ile parite: karsilastirma/T4",
                     col_widths=[2.2, 1.2], align=["left", "right"])
    os.environ.pop("FASTXAI_RESULTS_ARM", None)
    return out


# --------------------------------------------------------------------------- karşılaştırma
def _fmt(v):
    if pd.isna(v):
        return "—"
    v = float(v)
    if abs(v) >= 1000:
        return tr_int(int(round(v)))
    return tr(v, 3) if abs(v) < 10 else tr(v, 1)


def comparison() -> list:
    apply_style()
    d = {"base": CMP, "figures": CMP / "figures", "tables": CMP / "tables", "data": CMP / "data"}
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    M = pd.read_csv(d["data"] / "step21_metrics.csv", dtype={"adim": str})
    R = pd.read_csv(d["data"] / "step21_runs.csv")
    P = pd.read_csv(d["data"] / "step21_parity.csv") if (d["data"] / "step21_parity.csv").stat().st_size > 1 else pd.DataFrame()
    T = pd.read_csv(d["data"] / "step21_pytest.csv") if (d["data"] / "step21_pytest.csv").stat().st_size > 1 else pd.DataFrame()
    out = []
    cond = (f"Docker: Linux arm64 VM (Docker Desktop, 8 CPU, 4 GB), Python 3.11.15, Redis 7.2.8, GCC 12.2 · yerel: macOS, "
            f"Apple M1, 8 GB, clang 16 · {len(R)} iş, adım 17 ölçüm protokolü (host'ta VM dışı CPU)")

    # T1 + F1 — ortam farkı: yerel ↔ Docker, aynı motor ve indeks
    loc = M[M.ortam == "yerel"]
    dk = M[M.ortam == "docker"]
    E = loc.merge(dk, on=["adim", "olcum", "gosterge", "motor", "indeks"], suffixes=("_yerel", "_docker"))
    E["oran"] = E.deger_docker / E.deger_yerel.replace(0, np.nan)
    E.to_csv(d["data"] / "step21_env_diff.csv", index=False)
    rows = [[f"{r.adim} · {r.olcum}", r.gosterge, f"{ENG[r.motor]} · {IDX[r.indeks]}", _fmt(r.deger_yerel), _fmt(r.deger_docker),
             f"{tr(r.oran, 2)}×" if pd.notna(r.oran) else "—"] for r in E.itertuples()]
    out += table(rows, ["Adım · ölçüm", "Gösterge", "Kol", "Yerel", "Docker", "Docker /\nyerel"], d, "T1_ortam_farki",
                 "Ortam farkı: yerel (macOS) ↔ Docker (Linux), aynı motor ve indeks", cond,
                 col_widths=[2.0, 4.2, 1.6, 1.0, 1.0, 0.8], align=["left", "left", "left", "right", "right", "right"])
    lat = E[E.gosterge.str.contains(r"\((ms|µs)\)") & E.oran.notna()].copy()
    lat = lat[~lat.gosterge.str.contains("ısıtma kapalı")]
    # adım 17'nin kuyruğa bağlı göstergeleri (acil açıklama, kuyruk) ortam hızını değil yük REJİMİNİ ölçer: aynı profil
    # Docker'da aşırı yük yaratmıyor → oran yanıltıcı; bunlar F3'te. Ayarlı profil (660/sn) yereldeki 600 ile "aynı ölçüm" değil.
    lat = lat[(lat.olcum != "dispatch_check_ayarli") & ~((lat.adim == "17") & lat.gosterge.str.contains("acil açıklama"))]
    lat["etiket"] = lat.adim + " · " + lat.olcum + " · " + lat.gosterge.str.replace(r" \((ms|µs)\)", "", regex=True) + \
        np.where(lat.motor == "tum", "", " · " + lat.motor.map(ENG))
    lat = lat.sort_values("oran")
    fig, ax = plt.subplots(figsize=(10, 0.27 * len(lat) + 1.6))
    y = np.arange(len(lat))
    ax.barh(y, lat.oran - 1, left=1, color=[SERIES[0] if v < 1 else SERIES[1] for v in lat.oran], height=0.7)
    ax.axvline(1, color=TEXT, lw=1)
    ax.set_yticks(y, lat.etiket, fontsize=7)
    ax.set_xscale("log")
    ax.set_xlabel("Docker / yerel (log; < 1: Docker daha hızlı)")
    from matplotlib.ticker import FixedLocator, NullFormatter, NullLocator
    lo_, hi_ = float(lat.oran.min()), float(lat.oran.max())
    ticks = [t for t in (0.03, 0.05, 0.1, 0.2, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0)
             if lo_ * 0.9 <= t <= hi_ * 1.1 or t == 1.0]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr(v, 2)))
    p = d["figures"] / "F1_ortam_orani.png"
    finish(fig, p, "Aynı ölçüm, aynı motor ve indeks: Docker yerelden hızlı mı yavaş mı?",
           "Adım 17'nin kuyruğa bağlı göstergeleri hariç (rejim farkı; F3) · " + cond, SRC + "step21_env_diff.csv")
    out.append(p)

    # T2 + F2 — motor farkı (Docker içinde), tam 2×2 ölçümlerde süre göstergeleri
    F = dk[dk.motor.isin(["scipy", "cpp_custom"]) & dk.indeks.isin(["t015", "adim20"])]
    Wm = F.pivot_table(index=["adim", "olcum", "gosterge", "indeks"], columns="motor", values="deger", aggfunc="first").reset_index()
    Wm = Wm.dropna(subset=["scipy", "cpp_custom"])
    Wm["oran"] = Wm.cpp_custom / Wm.scipy.replace(0, np.nan)
    Wm.to_csv(d["data"] / "step21_engine_diff.csv", index=False)
    Ws = Wm[Wm.gosterge.str.contains(r"\(ms\)")]
    rows = [[f"{r.adim} · {r.olcum}", r.gosterge, IDX[r.indeks], _fmt(r.scipy), _fmt(r.cpp_custom), f"{tr(r.oran, 2)}×"]
            for r in Ws.itertuples()]
    out += table(rows, ["Adım · ölçüm", "Gösterge", "İndeks", "scipy", "C++", "C++ / scipy"], d, "T2_motor_farki",
                 "Motor farkı Docker içinde: scipy ↔ C++ (aynı indeks, süre göstergeleri)", cond,
                 col_widths=[2.0, 4.2, 1.0, 1.0, 1.0, 0.9], align=["left", "left", "left", "right", "right", "right"])

    # T3 — indeks farkı (Docker içinde)
    Wi = F.pivot_table(index=["adim", "olcum", "gosterge", "motor"], columns="indeks", values="deger", aggfunc="first").reset_index()
    Wi = Wi.dropna(subset=["t015", "adim20"])
    Wi.to_csv(d["data"] / "step21_index_diff.csv", index=False)
    rows = [[f"{r.adim} · {r.olcum}", r.gosterge, ENG[r.motor], _fmt(r.t015), _fmt(r.adim20)] for r in Wi.itertuples()
            if not str(r.gosterge).startswith("parite")]
    out += table(rows, ["Adım · ölçüm", "Gösterge", "Motor", "T = 0,15", "Adım 20"], d, "T3_indeks_farki",
                 "İndeks farkı Docker içinde: T = 0,15 ↔ adım 20 indeksi (aynı motor)", cond,
                 col_widths=[2.0, 4.4, 1.0, 1.0, 1.0], align=["left", "left", "left", "right", "right"])

    # F2 — ana gecikmeler yan yana: yerel, Docker 2×2
    keys = [("15", "async_check_4w", "yüksüz: ön açıklama p50 (ms)"), ("15", "async_check_4w", "yüksüz: bekleyen p50 (ms)"),
            ("14", "api_latency", "HTTP: ön açıklama p50 (ms)"), ("14", "api_latency", "HTTP: TreeSHAP yolu p50 (ms)"),
            ("16", "verification_check", "acil hat tekil TreeSHAP p50 (ms)"),
            ("17", "dispatch_check", "geri_basinc_acik: ilk yanıt p95, tepe (ms)")]
    series = [("yerel", "scipy", "t015", NEUTRAL, "yerel · scipy · T = 0,15")] + \
             [("docker", e, i, c, f"Docker · {ENG[e]} · {IDX[i]}") for (e, i), c in
              zip([("scipy", "t015"), ("scipy", "adim20"), ("cpp_custom", "t015"), ("cpp_custom", "adim20")],
                  ["#9ec5f4", SERIES[0], "#f4b89a", SERIES[1]])]
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.2))
    for ax, (a, o, g) in zip(axes.flat, keys):
        vals = []
        for env_, e, i, c, lab in series:
            q = M[(M.adim == a) & (M.olcum == o) & (M.gosterge == g) & (M.ortam == env_) & (M.motor == e) & (M.indeks == i)]
            vals.append(float(q.deger.iloc[0]) if len(q) else np.nan)
        x = np.arange(len(series))
        ax.bar(x, vals, color=[s[3] for s in series], edgecolor="white")
        for xi, v in zip(x, vals):
            if not np.isnan(v):
                ax.text(xi, v, tr(v, 2), ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks([])
        ax.set_title(f"{a} · {g}", loc="left", fontsize=8.5)
        ax.set_ylim(0, np.nanmax(vals) * 1.2 if np.isfinite(np.nanmax(vals)) else 1)
        tr_axis(ax)
    from matplotlib.patches import Patch
    axes[0, 0].legend([Patch(color=s[3]) for s in series], [s[4] for s in series], loc="lower left", fontsize=7,
                      framealpha=0.9, frameon=True)
    p = d["figures"] / "F2_gecikmeler_yan_yana.png"
    finish(fig, p, "Ana gecikmeler: yerel ve Docker'ın dört kolu", cond, SRC + "step21_metrics.csv")
    out.append(p)

    # F3 — sevkiyat (adım 17): koşul başına tepe dönemi acil açıklama p95 ve ilk yanıt p95
    conds = ["dogrulama_kapali", "geri_basinc_acik", "geri_basinc_kapali"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    for ax, (g, lab) in zip(axes, (("acil açıklama p95, tepe (ms)", "Acil açıklamanın hazır olması p95, tepe (ms)"),
                                   ("ilk yanıt p95, tepe (ms)", "İlk yanıt p95, tepe (ms)"))):
        w = 0.115
        for j, (env_, e, i, c, lab2) in enumerate(series):
            vals = []
            for cnd in conds:
                q = M[(M.olcum == "dispatch_check") & (M.gosterge == f"{cnd}: {g}") & (M.ortam == env_) & (M.motor == e) & (M.indeks == i)]
                vals.append(float(q.deger.iloc[0]) if len(q) else np.nan)
            ax.bar(np.arange(3) + (j - 3) * w, vals, w, color=c, label=lab2, edgecolor="white")
        for j2, (e2, c2, lab3) in enumerate((("scipy", "#6c5ce7", "Docker ayarlı profil · scipy · T = 0,15"),
                                             ("cpp_custom", "#a29bfe", "Docker ayarlı profil · C++ · T = 0,15"))):
            vals = []
            for cnd in conds:
                q = M[(M.olcum == "dispatch_check_ayarli") & (M.gosterge == f"{cnd}: {g}") & (M.ortam == "docker") & (M.motor == e2)]
                vals.append(float(q.deger.iloc[0]) if len(q) else np.nan)
            if not all(np.isnan(vals)):
                ax.bar(np.arange(3) + (2 + j2) * w, vals, w, color=c2, label=lab3, edgecolor="white", hatch="//")
        ax.set_xticks(range(3), ["doğrulama kapalı", "geri basınç açık\n(sistem)", "geri basınç kapalı"])
        ax.set_ylabel(lab)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.55)
        tr_axis(ax)
    axes[1].legend(fontsize=7, loc="upper center", ncol=2, framealpha=0.9, frameon=True)
    p = d["figures"] / "F3_sevkiyat.png"
    finish(fig, p, "Adım 17'nin tepe / durgunluk ölçümü Docker'da: geri basınç aynı etkiyi gösteriyor mu?",
           "Aynı profil (tepe 600/sn) Docker'da aşırı yük yaratmıyor (kuyruk birikmiyor); ayarlı profil (tepe 660/sn) yereldeki "
           "1,1 × kapasite oranını kuruyor. scipy kollarının ilk ölçümü data/ilk_olcum/ altında; buradakiler yeni geçerlilik "
           "ölçütleriyle (istemci gecikmesi, TreeSHAP kayması) · " + cond, SRC + "step21_metrics.csv")
    out.append(p)

    # F4 — worker havuzları
    q = M[M.olcum == "worker_pool_check"]
    labs = [g.replace(": iş hızı (görev/sn)", "") for g in q[q.gosterge.str.contains("iş hızı")].gosterge.unique()]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = np.arange(len(labs))
    for j, (env_, c, lab) in enumerate((("yerel", NEUTRAL, "yerel (macOS)"), ("docker", SERIES[0], "Docker (Linux)"))):
        vals = [float(q[(q.ortam == env_) & (q.gosterge == f"{lb}: iş hızı (görev/sn)")].deger.iloc[0]) for lb in labs]
        errs = [int(q[(q.ortam == env_) & (q.gosterge == f"{lb}: hatalı görev")].deger.iloc[0]) for lb in labs]
        ax.bar(x + (j - 0.5) * 0.38, vals, 0.38, color=c, label=lab, edgecolor="white")
        for xi, v, e in zip(x, vals, errs):
            ax.text(xi + (j - 0.5) * 0.38, v + 8, tr(v, 0) + ("\nHATA" if e else ""), ha="center", fontsize=7.5,
                    color=SERIES[1] if e else TEXT)
    ax.set_xticks(x, [lb.replace(", ", "\n") for lb in labs], fontsize=8)
    ax.set_ylabel("İş hızı (görev/sn)")
    tr_axis(ax)
    ax.legend(fontsize=8)
    p = d["figures"] / "F4_isci_havuzlari.png"
    finish(fig, p, "Celery worker havuzları: prefork Linux'ta çalışıyor", "prefork yalnızca 50 görevle denendi (yerelde "
           "hata verdiği için az tutulmuştu; kurulum süresi dahil, solo ile adil kıyaslanamaz) · " + cond, SRC + "step21_metrics.csv")
    out.append(p)

    # T4 — parite ve platform belirlenimciliği
    if len(P):
        rows = [[r.karsilastirma, r.oge, tr_int(int(r.n)), tr_int(int(r.farkli)),
                 ("—" if not r.farkli else "bayt farklı" if "boru" in r.karsilastirma
                  else f"{float(r.en_buyuk_fark):.1e}".replace(".", ","))] for r in P.itertuples()
                if r.farkli or "boru" in r.karsilastirma or r.oge in ("decision", "is_served", "centroid_id", "top1_match")]
        out += table(rows, ["Karşılaştırma", "Öğe", "n", "Farklı", "En büyük fark"], d, "T4_parite",
                     "Docker (Linux) ↔ macOS: belirlenimci sonuçlar aynı mı?", cond,
                     col_widths=[3.0, 2.6, 0.9, 0.8, 1.1], align=["left", "left", "right", "right", "right"])
    # T5 — testler
    if len(T):
        s = T[T.kosum.isin(["C++ açık", "FASTXAI_USE_CPP=0"])]
        rows = [[r.kosum, tr_int(int(r.toplam)), tr_int(int(r.toplam - r.basarisiz - r.atlanan)), tr_int(int(r.basarisiz)),
                 tr_int(int(r.atlanan)), tr(r.sure_sn, 1)] for r in s.itertuples()]
        out += table(rows, ["Koşum", "Toplam", "Geçen", "Başarısız", "Atlanan", "Süre (sn)"], d, "T5_testler",
                     "Test paketi Docker'da (Linux)", "Atlananlar: yerel results/ verisini ya da git'i gerektiren rapor testleri "
                     "ve C++ kapalıyken C++ testleri (liste: data/step21_pytest.csv) · " + cond,
                     col_widths=[2.0, 0.8, 0.8, 0.9, 0.9, 0.9], align=["left"] + ["right"] * 5)
    # T6 + F5 — koşullar: işler, geçerlilik, host CPU
    rows = [[r.is_, r.kol, tr_int(int(r.deneme_sayisi)), "evet" if r.gecerli else "HAYIR", tr(r.sure_sn / 60, 1),
             tr(r.host_dis_cpu_ort, 1)] for r in R.rename(columns={"is": "is_"}).itertuples()]
    out += table(rows, ["İş", "Kol", "Deneme", "Geçerli", "Süre (dk)", "VM dışı host\nCPU ort. (%)"], d, "T6_kosumlar",
                 f"Docker işleri ve ölçüm protokolü ({len(R)} iş; geçersiz deneme toplamı {int(R.gecersiz_deneme.sum())})", cond,
                 col_widths=[1.8, 3.4, 0.7, 0.7, 0.8, 1.2], align=["left", "left", "right", "left", "right", "right"])
    fig, ax = plt.subplots(figsize=(12, 4))
    x = np.arange(len(R))
    ax.bar(x, R.host_dis_cpu_ort, color=[SERIES[0] if v else SERIES[1] for v in R.gecerli], width=0.8)
    ax.axhline(18, color=NEUTRAL, ls="--", lw=1)
    ax.text(len(R) - 0.5, 18.5, "sınır %18", ha="right", fontsize=8, color=TEXT_2)
    ax.set_xticks(x, [i.split("__")[0] for i in R.id], rotation=90, fontsize=6.5)
    ax.set_ylabel("VM dışı host CPU, ort. (%)")
    tr_axis(ax)
    p = d["figures"] / "F5_host_cpu.png"
    finish(fig, p, "Ölçüm protokolü: her işte Docker VM'nin dışındaki CPU (macOS uygulamaları)",
           "Turuncu: son denemesi de geçersiz kalan iş · geçersiz denemeler bir kez tekrarlandı (T6) · " + cond,
           SRC + "step21_runs.csv")
    out.append(p)
    out += _extra_tables(d, cond)
    out += table(STEP21_DECISIONS, ["Soru", "Karar (kullanıcı)", "Gerekçe"], d, "T7_kararlar",
                 "Adım 21 kararları (ILERLEME.md → K26)", col_widths=[1.8, 2.4, 4.2], align=["left"] * 3)
    if STEP21_BUGS:
        out += table(STEP21_BUGS, ["Hata / sorun", "Nasıl bulundu", "Etkisi", "Düzeltme"], d, "T8_hata_kaydi",
                     "Adım 21'de bulunan ve düzeltilen sorunlar", col_widths=[2.8, 2.0, 2.2, 2.4], align=["left"] * 4)
    out += compose_outputs()
    return out


def _extra_tables(d, cond) -> list:
    """T9 CPU sınırı, T10 platform belirlenimciliği (Linux'ta sıfırdan eğitilen model), T11 yeni geçerlilik ölçütlerinin
    adım 17 koşumlarına geriye dönük uygulanması."""
    out = []
    s15 = DOCK / "step15_asenkron_mimari"
    a = s15 / "motor_cpp_custom/indeks_adim20/data/step15_async_report_4w.json"
    b = next(iter(sorted(s15.glob("cpu_sinirli_*/motor_cpp_custom/indeks_adim20/data/step15_async_report_4w.json"))), None)
    if a.exists() and b:
        rows = []
        for lab, f in (("sınırsız (VM'nin 8 CPU'su)", a), (f"cpus = {b.parts[-5].split('_')[-1]}", b)):
            r = json.loads(f.read_text())
            rows.append([lab, tr(r["paced"]["responses_ms"]["preliminary"]["p50"], 3), tr(r["paced"]["responses_ms"]["pending"]["p50"], 3),
                         tr_int(int(round(r["burst"]["send_rate_per_s"]))), tr_int(r["burst"]["max_sampled_queue_depth"]),
                         tr(r["burst"]["completion_ms"]["p50"], 2), tr(r["burst"]["completion_ms"]["p99"], 2)])
        out += table(rows, ["Docker CPU", "Yüksüz ön açıklama\np50 (ms)", "Yüksüz bekleyen\np50 (ms)", "Patlama gönderim\n(istek/sn)",
                            "En derin\nkuyruk", "Tamamlanma\np50 (ms)", "Tamamlanma\np99 (ms)"], d, "T9_cpu_siniri",
                     "CPU sınırının etkisi (4 worker, C++, adım 20 indeksi; tek istemci)",
                     "Tek istemcili ölçüm 4 çekirdeği zaten doldurmuyor → fark yok; etkisi eşzamanlı yükte ölçülmeli (adım 22) · " + cond,
                     col_widths=[2.0, 1.3, 1.3, 1.3, 0.9, 1.1, 1.1], align=["left"] + ["right"] * 6)
    pj = DOCK / "platform_belirlenimcilik/tek_kol/data/step21_pipeline.json"
    if pj.exists():
        j = json.loads(pj.read_text())
        mh, md = j["model_meta"]["host"], j["model_meta"]["docker"]
        ev = j.get("offline_eval", {})
        def g(e, k1, k2):
            return e.get(k1, {}).get(k2) if e else None
        rows = [["model_version", mh["model_version"], md["model_version"]],
                ["kullanılan öznitelik", tr_int(mh["n_features_used"]), tr_int(md["n_features_used"])],
                ["AUC (val / test)", f"{tr(mh['auc']['val'], 4)} / {tr(mh['auc']['test'], 4)}",
                 f"{tr(md['auc']['val'], 4)} / {tr(md['auc']['test'], 4)}"]]
        if ev.get("host") and ev.get("docker"):
            eh, ed = ev["host"], ev["docker"]
            rows += [["kapılar (val'de seçildi)", f"{tr(eh['gates']['accept'], 2)} / {tr(eh['gates']['reject'], 2)}",
                      f"{tr(ed['gates']['accept'], 2)} / {tr(ed['gates']['reject'], 2)}"],
                     ["hit (test)", f"%{tr(100 * g(eh, 'rates', 'hit_rate'))}", f"%{tr(100 * g(ed, 'rates', 'hit_rate'))}"],
                     ["kapsam (test)", f"%{tr(100 * g(eh, 'rates', 'served_rate'))}", f"%{tr(100 * g(ed, 'rates', 'served_rate'))}"],
                     ["top-1 (sunulanlar)", f"%{tr(100 * g(eh, 'served', 'top1_match'))}", f"%{tr(100 * g(ed, 'served', 'top1_match'))}"],
                     ["kritik tutarsızlık", f"%{tr(100 * g(eh, 'served', 'critical_discrepancy_rate'))}",
                      f"%{tr(100 * g(ed, 'served', 'critical_discrepancy_rate'))}"]]
        out += table(rows, ["", "Host (macOS) boru hattı", "Linux'ta sıfırdan"], d, "T10_platform_belirlenimcilik",
                     "Aynı veri, kod ve ayarlar: model eğitimi platformlar arasında aynı çıkıyor mu?",
                     "Bölmeler ve önişleme bayt düzeyinde aynı (T4); XGBoost modeli farklı. Linux hattı config'teki adım 20 eşikleriyle, "
                     "kendi val kapı seçimiyle değerlendirildi · " + cond, col_widths=[2.2, 2.2, 2.2], align=["left", "right", "right"])
    ff = d["data"] / "step21_dispatch_protocol_flags.csv"
    if ff.exists():
        F = pd.read_csv(ff)
        rows = [[r.kaynak.replace("/data", ""), int(r.run), r.condition, tr(r.peak_lateness_ms, 1),
                 "—" if pd.isna(r.treeshap_drift) else f"%{tr(100 * r.treeshap_drift, 1)}", "evet" if r.valid else "HAYIR"]
                for r in F.itertuples() if not r.valid]
        n_all = len(F)
        out += table(rows or [["—", "", "", "", "", ""]], ["Kaynak (kol)", "Koşum", "Koşul", "İstemci gecikmesi\n(ms)",
                                                          "TreeSHAP\nkayması", "Geçerli"], d, "T11_protokol_isaretleri",
                     f"Yeni geçerlilik ölçütleri geriye dönük: {n_all} koşumdan {len(rows)}'i geçersiz",
                     "Ölçütler: tepe döneminde istemci gecikmesi ≤ 10 ms, tepe TreeSHAP ilk koşuma göre ≤ %5 yavaş. İşaretlenenlerin hepsi "
                     "scipy kollarının İLK ölçümünde (ilk_olcum/); yeniden koşulup geçerli bulundular. Yerel ölçüm ve C++ kolları temiz · "
                     + cond, col_widths=[3.6, 0.7, 1.6, 1.3, 1.0, 0.8], align=["left", "right", "left", "right", "right", "left"])
    return out


def compose_outputs() -> list:
    d = {"base": DOCK / "compose", "figures": DOCK / "compose" / "figures", "tables": DOCK / "compose" / "tables",
         "data": DOCK / "compose" / "data"}
    if not (d["data"] / "step21_compose_client.json").exists():
        return []
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    C = json.loads((d["data"] / "step21_compose_client.json").read_text())
    H = json.loads((d["data"] / "step21_compose_host.json").read_text())
    Q = pd.read_csv(d["data"] / "step21_compose_requests.csv")
    out = []
    cond = (f"Compose: 2 Redis + API + 4 acil + 1 doğrulama + sevkiyat + Beat, istemci ayrı konteynerde, HTTP (Compose ağı) · "
            f"adım 20 indeksi, C++ · VM dışı host CPU ort. %{tr(H['host_external_cpu_mean'], 1)}")
    par = C["parity_with_offline"]
    fr = C["first_response_ms"]
    rows = [["docker compose up (sağlıklı olana kadar)", f"{tr(H['compose_up_seconds'], 1)} sn"],
            ["Servisler", "\n".join(", ".join(x) for x in np.array_split(sorted({s.get('Service', '') for s in H['services']}), 2))],
            ["HTTP hatası", tr_int(C["http_errors"])], ["Sunulan pay", f"%{tr(100 * C['served_rate'])}"],
            ["Final olmadan kalan", tr_int(C["left_without_final"])], ["Doğrulanmadan kalan", tr_int(C["left_without_verification"])],
            ["Karar aynı (çevrimdışı ile)", f"{tr_int(par['decision_equal'])} / {tr_int(par['n'])}"],
            ["Sunulma aynı", f"{tr_int(par['served_equal'])} / {tr_int(par['n'])}"],
            ["Olasılık aynı (6 hane)", f"{tr_int(par['probability_equal_6dp'])} / {tr_int(par['n'])}"],
            ["Patlama gönderim hızı", f"{tr(C['burst_send_rate_per_s'], 0)} istek/sn"]]
    stl = {"preliminary": "ön açıklama", "pending": "bekleyen"}
    phl = {"yuksuz": "yüksüz", "patlama": "patlama"}
    for ph in ("yuksuz", "patlama"):
        for st, v in fr[ph].items():
            rows.append([f"İlk yanıt, HTTP ({phl[ph]}, {stl.get(st, st)}) p50 / p99", f"{tr(v['p50'], 2)} / {tr(v['p99'], 2)} ms"])
        sv = C.get("server_completed_in_ms", {}).get(ph, {})
        if sv.get("n"):
            rows.append([f"Açıklamanın hazır olması, sunucu ölçümü\n({phl[ph]}, bekleyen) p50 / p99",
                         f"{tr(sv['p50'], 2)} / {tr(sv['p99'], 2)} ms"])
        rv = C["ready_ms_pending"][ph]
        if rv.get("n"):
            rows.append([f"  aynı, istemcide yoklamayla ({phl[ph]}; yoklama turu sınırlı)", f"{tr(rv['p50'], 1)} / {tr(rv['p99'], 1)} ms"])
    sv = C.get("server_verified_in_ms", {})
    if sv.get("n"):
        rows.append(["Doğrulamanın gelmesi, sunucu ölçümü\n(Beat 5 sn turları dahil) p50 / p99",
                     f"{tr(sv['p50'] / 1e3, 1)} / {tr(sv['p99'] / 1e3, 1)} sn"])
    out += table(rows, ["Gösterge", "Değer"], d, "T1_compose", "docker compose up ile bütün sistem: uçtan uca doğrulama", cond,
                 col_widths=[5.2, 3.6], align=["left", "left"])
    mem = [(s["Name"], s["MemUsage"].split("/")[0].strip()) for s in H["docker_stats"]]
    out += table([[n, m] for n, m in mem], ["Konteyner", "Bellek"], d, "T2_bellek", "Konteyner bellekleri (docker stats)",
                 cond, col_widths=[3.5, 1.5], align=["left", "right"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    for ax, ph in zip(axes, ("yuksuz", "patlama")):
        for k, (st, c) in enumerate((("preliminary", SERIES[0]), ("pending", SERIES[1]))):
            v = np.sort(Q[(Q.phase == ph) & (Q.stage0 == st)].first_ms.to_numpy())
            if len(v):
                ax.plot(v, np.arange(1, len(v) + 1) / len(v), color=c, lw=1.8,
                        label=f"{'ön açıklama' if st == 'preliminary' else 'bekleyen'} (n={tr_int(len(v))}, p50 {tr(np.median(v), 2)} ms)")
        ax.set_xscale("log")
        from matplotlib.ticker import FixedLocator, NullFormatter, NullLocator
        ax.xaxis.set_major_locator(FixedLocator([1, 1.5, 2, 3, 5, 10, 20, 50]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: tr(v, 1) if v < 10 else tr_int(int(v))))
        tr_axis(ax)
        ax.set_xlabel("İlk yanıt (ms, log)")
        ax.set_title("yüksüz" if ph == "yuksuz" else "patlama", loc="left", fontsize=10)
        ax.legend(fontsize=8, loc="lower right")
    axes[0].set_ylabel("Birikimli oran")
    p = d["figures"] / "F1_ilk_yanit.png"
    finish(fig, p, "Compose ağı üzerinden ilk yanıt: ön açıklama ve bekleyen yol", cond,
           "Kaynak: results/step21-docker/compose/data/step21_compose_requests.csv")
    out.append(p)
    return out


def readme() -> None:
    lines = ["# Adım 21 — Docker'da tekrarlanan ölçümler (yerel ölçümlerden ayrı)", "",
             "Kullanıcı kararları: K23 (#1, #5, #8) ve K26 ([ILERLEME.md](../../mdDosyalari/ILERLEME.md)). Bu klasör yalnızca "
             "Docker ölçümlerini ve yerel ↔ Docker karşılaştırmalarını içerir; yerel `results/stepNN_…` klasörlerine dokunulmaz.",
             "", "Üretim: `FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.docker_host run` (ölçüm, ~7 sa), "
             "`.venv/bin/python -m benchmark.compose_check host` (Compose doğrulaması), `.venv/bin/python -m benchmark.docker_compare` "
             "ve `.venv/bin/python -m benchmark.generate_reports step21` (görseller).", "",
             "Kol adları: `motor_<scipy|cpp_custom>/indeks_<t015|adim20>` (motor × indeks, 2×2) · `tum_motorlar/indeks_<…>` "
             "(betik motorları kendi içinde karşılaştırır) · `motor_<…>/indeksi_kendisi_kurar` (adım 20) · `tek_kol` · "
             "`cpu_sinirli_4/…` (cpus = 4). `t015` = adım 13–19'un yerel ölçümlerinin indeksi, `adim20` = şimdiki indeks.", "",
             "| Klasör | Kollar | Grafik | Tablo |", "|---|---|---|---|"]
    for p in sorted(x for x in DOCK.iterdir() if x.is_dir() and not x.name.startswith("_")):
        nf = len(list(p.rglob("figures/*.png")))
        nt = len(list(p.rglob("tables/*.png")))
        a = arms(p.name) if p.name not in ("karsilastirma", "compose") else ["—"]
        lines.append(f"| `{p.name}/` | {', '.join(f'`{x}`' for x in a) if a != ['—'] else '—'} | {nf} | {nt} |")
    lines += ["", "`_kosumlar/`: her işin günlüğü, konteyner koşulları (`<iş>.json`), host tarafı protokol kaydı "
              "(`<iş>.host.json`) ve host CPU örnekleri; `_kosumlar/ilk_olcum/`: yeniden koşulan 3 scipy sevkiyat kolunun ilk "
              "koşumlarının kayıtları (verileri `step17_beat_sevkiyat/<kol>/data/ilk_olcum/`).", "",
              "Yalnızca veri taşıyan kolların görselleri `karsilastirma/` altında: test paketi → `T5_testler`, Linux'ta sıfırdan boru "
              "hattı (`platform_belirlenimcilik/`) → `T4_parite` ve `T10_platform_belirlenimcilik`, CPU sınırı (`cpu_sinirli_4/`) → "
              "`T9_cpu_siniri`, adım 13 kolları → `T4_parite` (ve kol başına `T1_ozet`), yeni geçerlilik ölçütleri → `T11_protokol_isaretleri`.",
              "", "## karsilastirma/", "", "| Dosya | İçerik |", "|---|---|",
              "| `F1_ortam_orani` | Docker / yerel oranı, aynı motor ve indeks (süre göstergeleri) |",
              "| `F2_gecikmeler_yan_yana` | Ana gecikmeler: yerel ve Docker'ın dört kolu |",
              "| `F3_sevkiyat` | Adım 17: aynı profil ve ayarlı profil (660/sn), yerel ↔ Docker |",
              "| `F4_isci_havuzlari` | Celery havuzları: prefork Linux'ta çalışıyor |",
              "| `F5_host_cpu` | Her işte VM dışı host CPU'su (ölçüm protokolü) |",
              "| `T1_ortam_farki` / `T2_motor_farki` / `T3_indeks_farki` | Bütün göstergeler: ortam, motor ve indeks farkı |",
              "| `T4_parite` | Belirlenimci sonuçlar Docker ↔ macOS; boru hattı dosyaları |",
              "| `T5_testler` | Test paketi Docker'da |", "| `T6_kosumlar` | İşler, denemeler, geçerlilik, host CPU |",
              "| `T7_kararlar` / `T8_hata_kaydi` | Kararlar (K26) ve düzeltilen sorunlar |",
              "| `T9_cpu_siniri` | `cpus = 4` ↔ sınırsız |", "| `T10_platform_belirlenimcilik` | Linux'ta sıfırdan eğitilen model ↔ host modeli |",
              "| `T11_protokol_isaretleri` | Yeni geçerlilik ölçütlerinin geriye dönük işaretleri |",
              "", "Veri (`karsilastirma/data/`): `step21_metrics.csv` (uzun biçim, bütün göstergeler), `step21_env_diff.csv`, "
              "`step21_engine_diff.csv`, `step21_index_diff.csv`, `step21_parity.csv`, `step21_pytest.csv`, `step21_runs.csv`, "
              "`step21_dispatch_protocol_flags.csv`; `yerel/`: adım 14'ün yerel kayıtları ve macOS'ta kurulan T = 0,15 varyantının "
              "çevrimdışı sonucu (provenance.json)."]
    (DOCK / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def step21() -> list:
    apply_style()
    out = regenerate_arm_reports()
    out += step14_arm_outputs()
    out += step13_arm_outputs()
    out += comparison()
    readme()
    return out
