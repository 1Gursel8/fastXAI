"""Adım 22 — İkinci aşama (etkili etkenlerin birleşimleri) ve ideal Fast-XAI'nin seçimi (K23 #2–#3, K27 #1).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.ideal_selection phase2   # birleşim kolları
    .venv/bin/python -m benchmark.ideal_selection select                                            # seçim → ideal.json

Seçim ölçütü (kullanıcı kararı, K27 #1 — sonuçlar görülmeden tanımlandı):
  aday     : kapı kuralı wilson_upper, hedef 0,25 (K27 #2) ile kurulmuş her kol → val'de HER ağaçta kritik tutarsızlığın
             %95 Wilson üst sınırı ≤ %25 (kural gereği; ayrıca denetlenir)
  maliyet  : tekil sorgu p99 ≤ 1 ms (iki ağaç birlikte), indeks belleği ≤ 500 MB
  ölçüt    : en çok toplam kapsam (val served_rate)
  eşitlik  : kapsamı en iyi adayın bootstrap %95 GA alt sınırının üstünde olan adaylar istatistiksel olarak eşit sayılır;
             bunlar arasında en az bellek, sonra en düşük tekil p50 seçilir.
Doğrulama oranı 1,0 sabit (K27 #4); motor cpp_custom (K24); ε = 0.

İkinci aşama (K23 #2): tek etken taramasında kapsamı temel kolun bootstrap GA üst sınırının ÜSTÜNE çıkaran ve maliyet
kısıtını sağlayan etkenler "etkili" sayılır; her gruptan (d, öznitelik, ölçek, havuz, sınır) en iyi düzey alınır ve bu
düzeylerin bütün ≥ 2'li birleşimleri kurulur (tam çarpım değil). Etkileşim: birleşimin kapsam artışı ↔ tek tek artışların
toplamı.
"""
import itertools
import json
import logging
import sys

import pandas as pd

from app.config import load_config
from benchmark.ablation import STEP22, Ctx, arm_specs, conditions, run_arm, work_dir

log = logging.getLogger(__name__)
P99_MAX_US, MEM_MAX_MB = 1000.0, 500.0
FACTOR_KEYS = {"d": "d", "oznitelik": "extra_features", "olcek": "scale", "havuz": "pool", "sinir": "boundary"}


def load_arm(config, name):
    f = work_dir(config) / "arms" / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def combo_specs(config) -> list[dict]:
    f = work_dir(config) / "combos.json"
    return json.loads(f.read_text()) if f.exists() else []


def all_specs(config) -> list[dict]:
    return arm_specs() + combo_specs(config)


def meets_cost(r) -> bool:
    return r["latency_single_us"]["overall"]["p99_us"] <= P99_MAX_US and r["index_memory_mb"] <= MEM_MAX_MB


def effective_factors(config) -> dict:
    base = load_arm(config, "base")
    hi = base["val"]["overall"]["served_rate_ci"][1]
    best = {}
    for s in arm_specs():
        if s["group"] not in FACTOR_KEYS:
            continue
        r = load_arm(config, s["name"])
        if r is None or not meets_cost(r) or r["d"] < 5:      # D7: min_features altı kollar etken sayılmaz
            continue
        sr = r["val"]["overall"]["served_rate"]
        if sr > hi and (s["group"] not in best or sr > best[s["group"]][1]):
            best[s["group"]] = (s, sr)
    return {g: v[0] for g, v in best.items()}


def make_combos(config) -> list[dict]:
    eff = effective_factors(config)
    log.info("Etkili etkenler: %s", {g: s["name"] for g, s in eff.items()})
    B = next(s for s in arm_specs() if s["name"] == "base")
    combos = []
    for k in range(2, len(eff) + 1):
        for groups in itertools.combinations(sorted(eff), k):
            spec = {kk: v for kk, v in B.items()}
            names = []
            for g in groups:
                s = eff[g]
                key = FACTOR_KEYS[g]
                spec[key] = s[key]
                names.append(s["name"])
            spec.update({"name": "combo_" + "+".join(names), "group": "kombinasyon",
                         "label": " + ".join(eff[g]["label"] for g in groups), "factors": names})
            combos.append(spec)
    (work_dir(config) / "combos.json").write_text(json.dumps(combos, indent=1, ensure_ascii=False))
    return combos


def select(config) -> dict:
    rows = []
    for s in all_specs(config):
        r = load_arm(config, s["name"])
        if r is None:
            continue
        o, a, j = r["val"]["overall"], r["val"]["accept"], r["val"]["reject"]
        cand = (s["rule"] == "wilson_upper" and abs(s["target"] - 0.25) < 1e-9
                and r["d"] >= config.feature_selection.min_features)          # D7: spec'in alt sınırı (5)
        rows.append({
            "arm": s["name"], "group": s["group"], "label": s["label"], "candidate_rule": cand,
            "served_rate": o["served_rate"], "served_lo": o["served_rate_ci"][0], "served_hi": o["served_rate_ci"][1],
            "critical": o["critical_discrepancy"],
            "critical_accept": a["critical_discrepancy"], "critical_reject": j["critical_discrepancy"],
            "wilson_hi_accept": a["critical_discrepancy_wilson"][1], "wilson_hi_reject": j["critical_discrepancy_wilson"][1],
            "served_accept": a["served_rate"], "served_reject": j["served_rate"], "top1": o["top1_served"],
            "top3": o["top3_served"], "cosine": o["cosine_served"], "kendall": o["kendall_served"],
            "memory_mb": r["index_memory_mb"], "n_centroids": r["n_centroids_total"],
            "p50_us": r["latency_single_us"]["overall"]["p50_us"], "p99_us": r["latency_single_us"]["overall"]["p99_us"],
            "build_s": sum(b["seconds"]["clustering"] + b["seconds"]["centroid_shap"] for b in r["build"].values()),
            "t_accept": r["t_norm"]["accept"], "t_reject": r["t_norm"]["reject"],
            "gate_accept": r["gates"]["accept"], "gate_reject": r["gates"]["reject"], "d": r["d"]})
    df = pd.DataFrame(rows)
    df["meets_accuracy"] = (df["wilson_hi_accept"] <= 0.25 + 1e-12) & (df["wilson_hi_reject"] <= 0.25 + 1e-12)
    df["meets_cost"] = (df["p99_us"] <= P99_MAX_US) & (df["memory_mb"] <= MEM_MAX_MB)
    df["eligible"] = df["candidate_rule"] & df["meets_accuracy"] & df["meets_cost"]
    el = df[df["eligible"]].sort_values("served_rate", ascending=False)
    best = el.iloc[0]
    equiv = el[el["served_rate"] >= best["served_lo"]].sort_values(["memory_mb", "p50_us"])
    chosen = equiv.iloc[0]
    df["best_coverage"] = df["arm"] == best["arm"]
    df["statistically_equal"] = df["arm"].isin(equiv["arm"])
    df["selected"] = df["arm"] == chosen["arm"]
    spec = next(s for s in all_specs(config) if s["name"] == chosen["arm"])
    r = load_arm(config, chosen["arm"])
    ideal = {"spec": spec, "t_norm": r["t_norm"], "gates": r["gates"], "features": r["features"], "d": r["d"],
             "val": r["val"], "index_memory_mb": r["index_memory_mb"], "latency_single_us": r["latency_single_us"],
             "rule": {"criterion": "en çok val kapsamı; her ağaçta Wilson %95 üst sınırı ≤ %25; p99 ≤ 1 ms; bellek ≤ "
                                   "500 MB; bootstrap GA içinde eşitlikte en az bellek, sonra en düşük p50",
                      "best_coverage_arm": best["arm"], "equivalent_arms": equiv["arm"].tolist()}}
    (work_dir(config) / "ideal.json").write_text(json.dumps(ideal, indent=1, ensure_ascii=False, default=float))
    from benchmark.report_style import step_dirs
    dirs = step_dirs(f"{STEP22}/ideal_secim")
    df.to_csv(dirs["data"] / "step22_ideal_candidates.csv", index=False)
    (dirs["data"] / "step22_ideal_selection.json").write_text(json.dumps(
        {"conditions": conditions(config, {"selection_split": "val"}), "ideal": ideal,
         "constraints": {"p99_max_us": P99_MAX_US, "memory_max_mb": MEM_MAX_MB, "target": 0.25, "rule": "wilson_upper",
                         "confidence": 0.95, "verification_rate": 1.0, "engine": "cpp_custom", "epsilon": 0.0},
         "combos": combo_specs(config)}, indent=1, ensure_ascii=False, default=float))
    log.info("En çok kapsam: %s (%.4f, GA alt %.4f); eşdeğerler %s → SEÇİLEN %s", best["arm"], best["served_rate"],
             best["served_lo"], equiv["arm"].tolist(), chosen["arm"])
    return ideal


# ======================================================================== ideal yapılandırmanın sisteme kurulması
BACKUP_ITEMS = ["selected_features.json", "scaler_bounds.json", "index", "reports/gate_selection.json",
                "reports/gate_single_vs_dual.json", "reports/results_offline_test.csv", "reports/step13_offline_eval.json"]


def _set_yaml(text: str, section: str, key: str, value) -> str:
    """config.yaml'da `section:` bloğundaki `  key: değer` satırının yalnızca değerini değiştirir (yorumlar korunur)."""
    import re
    lines = text.split("\n")
    in_sec, done = False, False
    for i, ln in enumerate(lines):
        if re.match(rf"^{section}:\s*(#.*)?$", ln):
            in_sec = True
            continue
        if in_sec and re.match(r"^\S", ln):
            break
        m = re.match(rf"^(  {key}:\s*)([^#\n]*?)(\s*#.*)?$", ln) if in_sec else None
        if m:
            v = json.dumps(value) if isinstance(value, str) else ("true" if value is True else "false" if value is False else value)
            lines[i] = f"{m.group(1)}{v}{m.group(3) or ''}"
            done = True
            break
    if not done:
        raise KeyError(f"{section}.{key} config.yaml'da bulunamadı")
    return "\n".join(lines)


def install(config) -> dict:
    """İdeal yapılandırmayı sisteme işler: yedek → config.yaml → öznitelik seçimi / normalizasyon / indeks / kapı denetimi /
    çevrimdışı değerlendirme (sistemin kendi komutlarıyla) → ölçümdeki kolla parite."""
    import shutil
    import subprocess
    from app.config import DEFAULT_CONFIG_PATH
    ideal = json.loads((work_dir(config) / "ideal.json").read_text())
    s = ideal["spec"]
    if s.get("extra_features"):
        raise SystemExit("Öznitelik kolu (zorunlu/türetilmiş sütun) sistem hattında henüz desteklenmiyor: önce kod eklenmeli")
    art = config.path("artifacts_dir")
    bk = work_dir(config) / "backup_adim20"
    if not bk.exists():
        for it in BACKUP_ITEMS:
            src = art / it
            dst = bk / it
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst)
            elif src.exists():
                shutil.copy2(src, dst)
        shutil.copy2(DEFAULT_CONFIG_PATH, bk / "config.yaml")
    text = DEFAULT_CONFIG_PATH.read_text(encoding="utf-8")
    d = ideal["d"]
    changes = [("feature_selection", "max_features", d), ("clustering", "threshold_scale", float(s["scale"])),
               ("kdtree", "threshold_normalized_accept", ideal["t_norm"]["accept"]),
               ("kdtree", "threshold_normalized_reject", ideal["t_norm"]["reject"]),
               ("cache", "margin_gate_accept", ideal["gates"]["accept"]), ("cache", "margin_gate_reject", ideal["gates"]["reject"]),
               ("cache", "margin_gate_rule", s["rule"]), ("cache", "boundary_gate", bool(s["boundary"])),
               ("centroid_pool", "expand_reject", s["pool"] in ("reject", "both")),
               ("centroid_pool", "expand_accept", s["pool"] in ("accept", "both"))]
    for sec, key, val in changes:
        text = _set_yaml(text, sec, key, val)
    DEFAULT_CONFIG_PATH.write_text(text, encoding="utf-8")
    py = [sys.executable, "-m"]
    steps = (["app.pipeline.feature_selection"] if d != 10 else []) + ["app.pipeline.normalization", "app.core.index_builder",
                                                                       "benchmark.gate_selection"]
    for mod in steps:
        log.info("çalıştırılıyor: %s", mod)
        subprocess.run(py + [mod], check=True, cwd=config.config_dir.parent)
    # kapı denetimi: sistemin val kapı seçimi = ölçümdeki kolun kapıları
    sel = json.loads((art / "reports" / "gate_selection.json").read_text())["selected"]
    gate_ok = all(abs(sel[k]["gate"] - ideal["gates"][k]) < 1e-9 for k in ("accept", "reject"))
    for split in ("test",):
        subprocess.run(py + ["benchmark.offline_eval", split], check=True, cwd=config.config_dir.parent)
    rep = {"changes": [{"key": f"{a}.{b}", "value": c} for a, b, c in changes], "gate_selection_matches_arm": gate_ok,
           "gate_selection": sel, "backup": str(bk)}
    (work_dir(config) / "install.json").write_text(json.dumps(rep, indent=1, default=float))
    if not gate_ok:
        raise SystemExit(f"Kapı seçimi ölçümle uyuşmuyor: {sel} ↔ {ideal['gates']}")
    return rep


def before_after(config) -> pd.DataFrame:
    """Adım 20 sistemi (results/step20…/step20_before_after.csv, "after") ↔ ideal: val (seçim) ve test (offline_eval)."""
    from benchmark.report_style import RESULTS_DIR, step_dirs
    rows = []
    B = pd.read_csv(RESULTS_DIR / "step20_esik_optimizasyonu" / "data" / "step20_before_after.csv")
    for split in ("val", "test"):
        b = B[(B.config == "after") & (B.split == split)].set_index("tree")
        rows.append({"config": "Adım 20 (pay yok)", "split": split, "served_rate": b.loc["overall", "served_rate"],
                     "critical_discrepancy": b.loc["overall", "critical_discrepancy"],
                     "critical_accept": b.loc["accept", "critical_discrepancy"], "critical_reject": b.loc["reject", "critical_discrepancy"],
                     "served_accept": b.loc["accept", "served_rate"], "served_reject": b.loc["reject", "served_rate"],
                     "top1_served": 1 - b.loc["overall", "critical_discrepancy"]})
    ideal = json.loads((work_dir(config) / "ideal.json").read_text())
    v = ideal["val"]
    rows.append({"config": "İdeal (adım 22)", "split": "val", "served_rate": v["overall"]["served_rate"],
                 "critical_discrepancy": v["overall"]["critical_discrepancy"],
                 "critical_accept": v["accept"]["critical_discrepancy"], "critical_reject": v["reject"]["critical_discrepancy"],
                 "served_accept": v["accept"]["served_rate"], "served_reject": v["reject"]["served_rate"],
                 "top1_served": v["overall"]["top1_served"]})
    t = json.loads((config.path("artifacts_dir") / "reports" / "step13_offline_eval.json").read_text())
    rows.append({"config": "İdeal (adım 22)", "split": "test", "served_rate": t["rates"]["served_rate"],
                 "critical_discrepancy": t["served"]["critical_discrepancy_rate"],
                 "critical_accept": t["by_tree"]["accept"]["served"]["critical_discrepancy_rate"],
                 "critical_reject": t["by_tree"]["reject"]["served"]["critical_discrepancy_rate"],
                 "served_accept": t["by_tree"]["accept"]["served_rate"], "served_reject": t["by_tree"]["reject"]["served_rate"],
                 "top1_served": t["served"]["top1_match"], "hit_rate": t["rates"]["hit_rate"],
                 "near_boundary_served": t["by_boundary"]["near_boundary"]["served_rate"],
                 "near_boundary_top1": t["by_boundary"]["near_boundary"]["served"]["top1_match"]})
    df = pd.DataFrame(rows)
    d = step_dirs(f"{STEP22}/ideal_secim")["data"]
    df.to_csv(d / "step22_before_after.csv", index=False)
    (d / "step22_offline_test_ideal.json").write_text(json.dumps(t, indent=1, ensure_ascii=False))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    cmd = (sys.argv[1:] or ["select"])[0]
    fh = logging.FileHandler(work_dir(config) / f"ideal_{cmd}.log")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger().addHandler(fh)
    if cmd == "phase2":
        combos = make_combos(config)
        if combos:
            ctx = Ctx(config)
            for s in combos:
                run_arm(ctx, s)
        from benchmark.ablation import collect
        collect(config)
    elif cmd == "select":
        select(config)
    elif cmd == "before_after":
        print(before_after(config).to_string())
    elif cmd == "install":
        print(json.dumps(install(config), indent=1, default=float))
