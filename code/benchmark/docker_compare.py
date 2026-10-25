"""Adım 21 — Yerel ↔ Docker karşılaştırmasının VERİSİ (ölçüm yapmaz; kayıtlı verilerden toplar).

    .venv/bin/python -m benchmark.docker_compare        # → results/step21-docker/karsilastirma/data/
    .venv/bin/python -m benchmark.generate_reports step21

Kaynaklar:
  yerel  : results/stepNN_…/data (adım 15–20) ve code/artifacts/reports (adım 14; git'te değil → buraya kopyalanır)
  docker : results/step21-docker/<adım>/<kol>/data
Yerel ölçümlerin koşulu (K23 #5, #8): adım 13–18 scipy + T = 0,15 indeksi; adım 19 bütün motorlar, iki indeks
(adım 19 ve adım 20 sonrası tekrar); adım 20 C++ (indeksi kendisi kurar). Karşılaştırmalar:
  ortam farkı : yerel ↔ Docker, AYNI motor ve indeks
  motor farkı : Docker içinde scipy ↔ C++ (aynı indeks)
  indeks farkı: Docker içinde T = 0,15 ↔ adım 20 (aynı motor)
Çıktılar: step21_metrics.csv (uzun biçim: adım, ölçüm, gösterge, birim, ortam, motor, indeks, değer, kaynak),
step21_runs.csv (her işin koşulları ve host CPU'su), step21_parity.csv (belirlenimci karşılaştırmalar), yerel/
(adım 14'ün yerel kayıtlarının kopyası + provenance).
"""
import gzip
import hashlib
import json
import shutil
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

from benchmark.report_style import REPO_ROOT

RES = REPO_ROOT / "results"
DOCK = RES / "step21-docker"
OUT = DOCK / "karsilastirma" / "data"
LOCAL_ART = REPO_ROOT / "code" / "artifacts" / "reports"
ENGINES = ("scipy", "cpp_custom")
INDEXES = ("t015", "adim20")


def J(p: Path):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def dpath(slug, arm, name):
    return DOCK / slug / arm / "data" / name


def full_arms():
    return [(e, i, f"motor_{e}/indeks_{i}") for e in ENGINES for i in INDEXES]


# --------------------------------------------------------------------------- gösterge çıkarıcılar
def m_api_latency(d):
    s, h = d["summary"], d["http_total_ms"]
    return {"servis: ön açıklama p50 (ms)": s["served_total_p50_ms"], "servis: TreeSHAP yolu p50 (ms)": s["computed_total_p50_ms"],
            "HTTP: ön açıklama p50 (ms)": h["served"]["p50"], "HTTP: TreeSHAP yolu p50 (ms)": h["computed"]["p50"],
            "hızlanma, servis (×)": s["speedup_service_p50"], "hızlanma, HTTP (×)": s["speedup_http_p50"]}


def m_api_examples(d):
    w = d["mixed_workload"]
    return {"karışık iş yükü: Fast-XAI ort. (ms)": w["fastxai_sync"]["mean_ms"],
            "karışık iş yükü: önbelleksiz ort. (ms)": w["baseline_sync"]["mean_ms"],
            "karışık iş yükü: hızlanma (×)": w["mean_speedup_sync"], "sunulan pay": w["served_share"]}


def m_verification_cost(d):
    r1 = next(r for r in d["rates"] if r["verification_rate"] == 1.0)
    r0 = next(r for r in d["rates"] if r["verification_rate"] == 0.0)
    return {"CPU / önbelleksiz, doğrulama 1,0 toplu": r1["total_cpu_vs_baseline"]["batch"],
            "CPU / önbelleksiz, doğrulama 0,0": r0["total_cpu_vs_baseline"]["batch"],
            "önbelleksiz CPU (sn)": d["cpu_baseline_s"], "sunulan pay": d["served_share"]}


def m_async(d):
    p, b = d["paced"]["responses_ms"], d["burst"]
    out = {"yüksüz: ön açıklama p50 (ms)": p["preliminary"]["p50"], "yüksüz: bekleyen p50 (ms)": p["pending"]["p50"],
           "patlama: gönderim hızı (istek/sn)": b["send_rate_per_s"], "patlama: en derin kuyruk": b["max_sampled_queue_depth"],
           "patlama: tamamlanma p50 (ms)": b["completion_ms"]["p50"], "patlama: tamamlanma p99 (ms)": b["completion_ms"]["p99"],
           "worker SHAP bit düzeyinde aynı (pay)": d["parity"]["worker_shap_bit_exact"] / max(1, b["n_completed"])}
    return out


def m_latency_breakdown(d):
    return {f"{s['label']}: p50 (ms)": s["components_ms"]["wall_ms"]["p50"] for s in d["scenarios"]}


def m_warm_up(d):
    return {f"ısıtma {'açık' if k == 'on' else 'kapalı'}: ilk istek medyanı (ms)":
            float(np.median([run["first_requests"][0]["wall_ms"] for run in v])) for k, v in d.items()}


def m_pools(d):
    return {f"{p['label']}: iş hızı (görev/sn)": p["throughput_per_s"] for p in d["pools"]} | \
           {f"{p['label']}: hatalı görev": p["task_errors"] for p in d["pools"]}


def m_step16(d):
    c = d["cost"]
    return {"canlı kritik tutarsızlık": d["live_discrepancy"]["all"]["critical_discrepancy"],
            "çevrimdışıyla satır uyumu": d["parity_with_step13"]["top1_changed_agreement"],
            "toplu TreeSHAP, başvuru başına p50 (ms)": c["verify_treeshap_per_item_ms"]["p50"],
            "acil hat tekil TreeSHAP p50 (ms)": c["urgent_single_treeshap_ms"]["p50"],
            "ön açıklama yanıtı, doğrulama kaydıyla p50 (ms)": d["served_response_overhead_ms"]["1.0"]["p50"]}


def m_step17(d):
    out = {}
    for cond, v in d["by_condition"].items():
        out[f"{cond}: ilk yanıt p95, tepe (ms)"] = v["first_response_ms"]["tepe"]["p95"]
        out[f"{cond}: acil açıklama p95, tepe (ms)"] = v["urgent_ready_ms"]["tepe"]["p95"]
        out[f"{cond}: acil TreeSHAP p50 (ms)"] = v["urgent_treeshap_ms"]["p50"]
        out[f"{cond}: en derin acil kuyruk"] = v["max_urgent_depth"]
        out[f"{cond}: ortalama toplam CPU (%)"] = v["cpu_mean_percent"]["total"]
        if "verification" in v:
            out[f"{cond}: doğrulama gecikmesi p95 (sn)"] = v["verification"]["lag_s"]["p95"]
            out[f"{cond}: son tarih içinde doğrulanan pay"] = v["verification"]["within_deadline_share"]
    return out


def m_step18(d):
    out = {}
    for k, v in d["latency"].items():
        tree, eng, mode = k.split("/")
        out[f"{tree} · {eng} · {mode}: p50 (µs)"] = v["p50_us"]
    for k, v in d["parity"].items():
        for eng in ("cpp_custom", "scipy", "python_pure"):
            if eng in v:
                out[f"parite {k} · {eng} (pay)"] = v[eng]["sq_bitwise_equal"] / v[eng]["n"]
    for r in d["fp_contract"]:
        out[f"FMA deneyi {r['variant']} · {r['tree']}: farklı mesafe"] = r["sq_mismatch"]
    return out


def m_step19(d):
    s = d["selection"]
    out = {"seçilen leaf_size": s["leaf_size"], "seçilen motor": {"cpp_custom": 1, "scipy": 2, "python_pure": 3}[s["winner"]]}
    for e, v in s["best_leaf_per_engine"].items():
        out[f"{e}: en iyi leaf_size"] = v["leaf_size"]
        out[f"{e}: tekil p50 (µs)"] = v["p50"]
        out[f"{e}: tekil p99 (µs)"] = v["p99"]
    return out


def m_step20(d):
    out = {}
    for k in ("accept", "reject"):
        s = d["selected"][k]
        out[f"{k}: seçilen T"] = s["t_norm"]
        out[f"{k}: kapı"] = s["gate"]
        out[f"{k}: val kapsamı"] = s["served_rate"]
    out["test kapsamı (sonra)"] = d["before_after"]["after"]["test"]["overall"]["served_rate"]
    out["golden-section süresi, onay (sn)"] = d["searches"]["rebuild_accept"]["seconds"]
    out["ızgara süresi, yeniden kurarak (sn)"] = d["conditions"]["seconds"]["grid_rebuild"]
    return out


def m_step13(d):
    r, s = d["rates"], d["served"]
    return {"hit": r["hit_rate"], "kapsam": r["served_rate"], "top-1 (sunulanlar)": s["top1_match"],
            "kritik tutarsızlık": s["critical_discrepancy_rate"]}


# (adım, ölçüm, dosya, çıkarıcı, docker kolları, yerel kaynaklar {(motor, indeks): yol})
SPECS = [
    ("14", "api_latency", "step14_api", "step14_api_latency.json", m_api_latency, "full",
     {("scipy", "t015"): OUT / "yerel" / "step14_api_latency.json"}),
    ("14", "api_examples", "step14_api", "step14_api_examples.json", m_api_examples, "full",
     {("scipy", "t015"): OUT / "yerel" / "step14_api_examples.json"}),
    ("14", "verification_cost", "step14_api", "verification_cost.json", m_verification_cost, "full",
     {("scipy", "t015"): OUT / "yerel" / "verification_cost.json"}),
    ("15", "async_check_4w", "step15_asenkron_mimari", "step15_async_report_4w.json", m_async, "full",
     {("scipy", "t015"): RES / "step15_asenkron_mimari/data/step15_async_report_4w.json"}),
    ("15", "async_check_1w", "step15_asenkron_mimari", "step15_async_report_1w.json", m_async, "full",
     {("scipy", "t015"): RES / "step15_asenkron_mimari/data/step15_async_report_1w.json"}),
    ("15", "latency_breakdown", "step15_asenkron_mimari", "step15_latency_breakdown.json", m_latency_breakdown, "full",
     {("scipy", "t015"): RES / "step15_asenkron_mimari/data/step15_latency_breakdown.json"}),
    ("15", "warm_up", "step15_asenkron_mimari", "step15_warm_up.json", m_warm_up, "full",
     {("scipy", "t015"): RES / "step15_asenkron_mimari/data/step15_warm_up.json"}),
    ("15", "worker_pool_check", "step15_asenkron_mimari", "step15_worker_pools.json", m_pools, "single",
     {("scipy", "t015"): RES / "step15_asenkron_mimari/data/step15_worker_pools.json"}),
    ("16", "verification_check", "step16_iki_asamali_model", "step16_verification.json", m_step16, "full",
     {("scipy", "t015"): RES / "step16_iki_asamali_model/data/step16_verification.json"}),
    ("17", "dispatch_check", "step17_beat_sevkiyat", "step17_dispatch.json", m_step17, "full",
     {("scipy", "t015"): RES / "step17_beat_sevkiyat/data/step17_dispatch.json"}),
    ("17", "dispatch_check_ayarli", "step17_beat_sevkiyat", "step17_dispatch.json", m_step17, "calibrated",
     {("scipy", "t015"): RES / "step17_beat_sevkiyat/data/step17_dispatch.json"}),
    ("18", "cpp_check", "step18_cpp_kdtree", "step18_cpp.json", m_step18, "index",
     {("tum", "t015"): RES / "step18_cpp_kdtree/data/step18_cpp.json"}),
    ("19", "engine_compare", "step19_motor_karsilastirma", "step19_engines.json", m_step19, "index",
     {("tum", "t015"): RES / "step19_motor_karsilastirma/data/step19_engines.json",
      ("tum", "adim20"): RES / "step20_esik_optimizasyonu/motor_tekrari/data/step19_engines.json"}),
    ("20", "threshold_search", "step20_esik_optimizasyonu", "step20_threshold.json", m_step20, "engine",
     {("cpp_custom", "kendisi"): RES / "step20_esik_optimizasyonu/data/step20_threshold.json"}),
    ("13", "offline_eval", "step13_cevrimdisi_dogruluk", "step13_offline_eval.json", m_step13, "index",
     {("tum", "t015"): RES / "step13_cevrimdisi_dogruluk/data/step13_offline_eval.json"}),
]


def docker_arms(kind):
    if kind == "full":
        return [(e, i, f"motor_{e}/indeks_{i}") for e in ENGINES for i in INDEXES]
    if kind == "index":
        return [("tum", i, f"tum_motorlar/indeks_{i}") for i in INDEXES]
    if kind == "calibrated":                     # adım 17, Docker kapasitesine göre ayarlı tepe (yerelde 600 → ~1,1 × kapasite)
        from app.config import load_config
        pk = load_config().docker.dispatch_calibrated_peak
        return [(e, "t015", f"profil_tepe_{pk}/motor_{e}/indeks_t015") for e in ENGINES]
    if kind == "engine":
        return [(e, "kendisi", f"motor_{e}/indeksi_kendisi_kurar") for e in ENGINES]
    return [("scipy", "t015", "tek_kol")]


def collect_local_step14():
    (OUT / "yerel").mkdir(parents=True, exist_ok=True)
    prov = {}
    for name in ("step14_api_latency.json", "step14_api_examples.json", "verification_cost.json"):
        src = LOCAL_ART / name
        dst = OUT / "yerel" / name
        if src.exists():
            shutil.copyfile(src, dst)
            prov[name] = {"source": f"code/artifacts/reports/{name}",
                          "source_modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(src.stat().st_mtime)),
                          "sha256": hashlib.sha256(src.read_bytes()).hexdigest()[:16],
                          "condition": "adım 14 (scipy, T = 0,15 indeksi)"}
    if prov:
        (OUT / "yerel" / "provenance.json").write_text(json.dumps(prov, indent=2, ensure_ascii=False))


def metrics_frame() -> pd.DataFrame:
    rows = []
    for step, olcum, slug, fname, fn, kind, local in SPECS:
        for (e, i), p in local.items():
            d = J(p)
            if d is None:
                continue
            for k, v in fn(d).items():
                rows.append({"adim": step, "olcum": olcum, "gosterge": k, "ortam": "yerel", "motor": e, "indeks": i,
                             "deger": v, "kaynak": str(Path(p).relative_to(REPO_ROOT))})
        for e, i, arm in docker_arms(kind):
            p = dpath(slug, arm, fname)
            d = J(p)
            if d is None:
                continue
            for k, v in fn(d).items():
                rows.append({"adim": step, "olcum": olcum, "gosterge": k, "ortam": "docker", "motor": e, "indeks": i,
                             "deger": v, "kaynak": str(p.relative_to(REPO_ROOT))})
    return pd.DataFrame(rows)


def runs_frame() -> pd.DataFrame:
    rows = []
    for f in sorted((DOCK / "_kosumlar").glob("*.host.json")):
        h = J(f)
        c = J(f.with_name(f.name.replace(".host.json", ".json"))) or {}
        last = h["attempts"][-1]
        rows.append({"id": h["id"], "is": h["plan"]["job"], "kol": h["plan"]["arm"], "deneme_sayisi": len(h["attempts"]),
                     "gecersiz_deneme": sum(not a["valid"] for a in h["attempts"]), "gecerli": h["final_valid"],
                     "donus_kodu": h["final_returncode"], "sure_sn": last["seconds"],
                     "host_dis_cpu_ort": last["host_external_cpu_mean"], "host_dis_cpu_max": last["host_external_cpu_max"],
                     "host_docker_cpu_ort": last["host_docker_cpu_mean"], "baslangic": last["start"],
                     "derleyici": ((c.get("container") or {}).get("cpp") or {}).get("compiler"),
                     "cgroup_cpu_max": (c.get("container") or {}).get("cgroup_cpu_max"),
                     "vm_bellek_gb": (c.get("container") or {}).get("vm_memory_gb"),
                     "platform": (c.get("container") or {}).get("platform")})
    return pd.DataFrame(rows)


def parity_frame(t015_host_csv: Path | None) -> pd.DataFrame:
    """Belirlenimci karşılaştırmalar: çevrimdışı sonuçlar (Docker ↔ macOS, iki indeks), boru hattı dosyaları."""
    rows = []
    refs = {"adim20": LOCAL_ART / "results_offline_test.csv",
            "t015": t015_host_csv if t015_host_csv and t015_host_csv.exists() else OUT / "yerel" / "t015_results_offline_test.csv.gz"}
    for idx, ref in refs.items():
        dp = dpath("step13_cevrimdisi_dogruluk", f"tum_motorlar/indeks_{idx}", "step13_results_offline_test.csv.gz")
        if not (dp.exists() and Path(ref).exists()):
            continue
        d = pd.read_csv(dp, float_precision="round_trip")
        h = pd.read_csv(ref, float_precision="round_trip")
        for col in d.columns:
            neq = int((d[col] != h[col]).sum()) if not d[col].equals(h[col]) else 0
            if col != "SK_ID_CURR":
                rows.append({"karsilastirma": f"çevrimdışı test sonuçları, indeks {idx}", "oge": col, "n": len(d),
                             "farkli": neq, "en_buyuk_fark": float((d[col] - h[col]).abs().max())
                             if neq and d[col].dtype.kind == "f" else 0.0})
    f = DOCK / "platform_belirlenimcilik" / "tek_kol" / "data" / "step21_pipeline_files.csv"
    if f.exists():
        for r in pd.read_csv(f).itertuples():
            same = bool(r.bytes_equal) or bool(getattr(r, "arrays_equal", False) is True) or bool(getattr(r, "frames_equal", False) is True)
            rows.append({"karsilastirma": "boru hattı sıfırdan (Linux) ↔ host", "oge": r.file, "n": 1,
                         "farkli": 0 if same else 1, "en_buyuk_fark": 0.0, "bayt_ayni": bool(r.bytes_equal)})
    return pd.DataFrame(rows)


def pytest_frame() -> pd.DataFrame:
    rows = []
    d = DOCK / "testler" / "tek_kol" / "data"
    for name in ("cpp", "cpp_kapali"):
        x = d / f"pytest_{name}.xml"
        if not x.exists():
            continue
        s = ET.parse(x).getroot()
        s = s if s.tag == "testsuite" else s.find("testsuite")
        rows.append({"kosum": "C++ açık" if name == "cpp" else "FASTXAI_USE_CPP=0", "toplam": int(s.get("tests")),
                     "basarisiz": int(s.get("failures")) + int(s.get("errors")), "atlanan": int(s.get("skipped")),
                     "sure_sn": float(s.get("time"))})
        for tc in s.iter("testcase"):
            sk = tc.find("skipped")
            if sk is not None:
                rows.append({"kosum": "atlanan" + (" (C++ açık)" if name == "cpp" else " (C++ kapalı)"),
                             "test": f"{tc.get('classname')}::{tc.get('name')}", "neden": sk.get("message", "")[:120]})
    return pd.DataFrame(rows)


def retro_dispatch_flags() -> pd.DataFrame:
    """Adım 17 ölçümlerine (yerel + bütün Docker kolları, ilk ölçümler dahil) yeni geçerlilik ölçütlerinin geriye
    dönük uygulanması (benchmark.measure_protocol)."""
    from app.config import load_config
    from benchmark.measure_protocol import retro_flags
    P = load_config().benchmark.protocol
    files = sorted((DOCK / "step17_beat_sevkiyat").rglob("step17_requests.csv.gz")) + \
        [RES / "step17_beat_sevkiyat/data/step17_requests.csv.gz"]
    out = []
    for f in files:
        R = pd.read_csv(f, low_memory=False, usecols=["run", "condition", "sent_t", "sched_t", "phase",
                                                      "urgent_treeshap_ms", "served"])
        R["served"] = R["served"].astype(bool)
        F = retro_flags(R, P)
        if f.is_relative_to(DOCK):
            rel = f.parent.relative_to(DOCK / "step17_beat_sevkiyat").as_posix()
            lab = rel.replace("/data/ilk_olcum", " (ilk ölçüm)").replace("/data", "")
        else:
            lab = "yerel"
        F.insert(0, "kaynak", lab)
        out.append(F)
    return pd.concat(out, ignore_index=True)


def main(t015_host_csv: str | None = None) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    collect_local_step14()
    if t015_host_csv and Path(t015_host_csv).exists():          # macOS'ta kurulan T = 0,15 varyantının çevrimdışı sonucu
        with open(t015_host_csv, "rb") as f_in, gzip.open(OUT / "yerel" / "t015_results_offline_test.csv.gz", "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
    M, R, P, T = metrics_frame(), runs_frame(), parity_frame(None), pytest_frame()
    retro_dispatch_flags().to_csv(OUT / "step21_dispatch_protocol_flags.csv", index=False)
    M.to_csv(OUT / "step21_metrics.csv", index=False)
    R.to_csv(OUT / "step21_runs.csv", index=False)
    P.to_csv(OUT / "step21_parity.csv", index=False)
    T.to_csv(OUT / "step21_pytest.csv", index=False)
    return {"metrics": len(M), "runs": len(R), "parity": len(P), "pytest": len(T)}


if __name__ == "__main__":
    import sys
    print(main(sys.argv[1] if len(sys.argv) > 1 else None))
