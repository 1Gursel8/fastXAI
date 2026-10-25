"""Adım 21 — Docker'da tekrar ölçüm: KONTEYNER İÇİ koşucu (K23, K26).

Host tarafındaki yönetici (benchmark/docker_host.py) her işi ayrı, temiz bir konteynerde çalıştırır:
    python -m benchmark.docker_suite prepare                 # indeks varyantları (t015) — kalıcı Docker volume'una
    python -m benchmark.docker_suite run <iş> <motor> <indeks>
    python -m benchmark.docker_suite plan                    # iş listesi (JSON)

Kullanıcı kararları (adım 21 başı):
  - Ölçüm konteyneri: betikler yereldeki süreç düzeniyle (kendi redis-server ve worker süreçleri) çalışır; tek fark
    ortam (Linux VM). Compose yığını ayrıca kurulur ve ağ üzerinden doğrulanır (benchmark/compose_check.py).
  - Motor × indeks: eksen anlamlıysa 2×2; ekseni kendi içinde karşılaştıran ölçümlerde azaltılır (PLAN).
  - Model, indeks ve veri host'tan salt okunur; adım 20 indeksi host'unki, t015 indeksi konteynerde aynı kodla
    yeniden kurulur (host'taki eski indeksle bit düzeyinde karşılaştırılır).
  - Kaynak sınırı yok; ek olarak async_check bir kez docker.limited_cpus ile.
Çıktı düzeni: results/step21-docker/<adım klasörü>/<kol>/{data,figures,tables} (report_style.step_dirs, ortam
değişkenleri FASTXAI_RESULTS_DIR + FASTXAI_RESULTS_ARM). Her işin günlüğü ve koşulları: results/step21-docker/_kosumlar/.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from app.config import load_config, write_variant

CODE_DIR = Path(__file__).resolve().parents[1]
VARIANTS_DIR = CODE_DIR / "artifacts_variants"          # Docker'da kalıcı volume (prepare bir kez kurar)
SHARED_ITEMS = ("model", "splits", "preprocessor.json", "scaler_bounds.json", "selected_features.json")

# İş tanımları. axes: full = motor × indeks (2×2) · index = yalnızca indeks (motorları kendi içinde karşılaştırır)
# · engine = yalnızca motor (indeksi kendisi kurar) · single = tek kol.
# collect: betiğin artifacts/reports altına yazdığı dosyalar → o kolun data/ klasörüne (export_results deseni).
JOBS = {
    "api_latency":        {"slug": "step14_api", "axes": "full", "cmd": ["benchmark.api_latency"],
                           "collect": ["step14_api_latency.json"]},
    "api_examples":       {"slug": "step14_api", "axes": "full", "cmd": ["benchmark.api_examples"],
                           "collect": ["step14_api_examples.json"]},
    "verification_cost":  {"slug": "step14_api", "axes": "full", "cmd": ["benchmark.verification_cost"],
                           "collect": ["verification_cost.json"]},
    "async_check_4w":     {"slug": "step15_asenkron_mimari", "axes": "full", "redis": True, "workers": (4, 0),
                           "cmd": ["benchmark.async_check", "4w"], "collect": ["step15_async_report_4w.json"]},
    "async_check_1w":     {"slug": "step15_asenkron_mimari", "axes": "full", "redis": True, "workers": (1, 0),
                           "cmd": ["benchmark.async_check", "1w"], "collect": ["step15_async_report_1w.json"]},
    "latency_breakdown":  {"slug": "step15_asenkron_mimari", "axes": "full", "redis": True,
                           "cmd": ["benchmark.latency_breakdown"], "collect": ["step15_latency_breakdown.json"]},
    "warm_up":            {"slug": "step15_asenkron_mimari", "axes": "full", "redis": True,
                           "cmd": ["benchmark.latency_breakdown", "cold"], "collect": ["step15_warm_up.json"]},
    "worker_pool_check":  {"slug": "step15_asenkron_mimari", "axes": "single", "redis": True,
                           "cmd": ["benchmark.worker_pool_check"], "collect": []},
    "verification_check": {"slug": "step16_iki_asamali_model", "axes": "full", "redis": True, "workers": (4, 1),
                           "cmd": ["benchmark.verification_check"], "collect": []},
    "dispatch_check":     {"slug": "step17_beat_sevkiyat", "axes": "full", "redis": True,
                           "cmd": ["benchmark.dispatch_check"], "collect": []},
    "offline_eval":       {"slug": "step13_cevrimdisi_dogruluk", "axes": "index", "cmd": ["benchmark.offline_eval", "test"],
                           "collect": ["results_offline_test.csv", "step13_offline_eval.json"]},
    "cpp_check":          {"slug": "step18_cpp_kdtree", "axes": "index", "cmd": ["benchmark.cpp_check"], "collect": []},
    "engine_compare":     {"slug": "step19_motor_karsilastirma", "axes": "index", "cmd": ["benchmark.engine_compare"],
                           "collect": []},
    "threshold_search":   {"slug": "step20_esik_optimizasyonu", "axes": "engine", "cmd": ["benchmark.threshold_search"],
                           "collect": [], "report": "step20"},
    "pytest":             {"slug": "testler", "axes": "single", "cmd": None, "collect": []},
    "pipeline_determinism": {"slug": "platform_belirlenimcilik", "axes": "single", "cmd": None, "collect": []},
    "dispatch_check_calibrated": {"slug": "step17_beat_sevkiyat", "axes": "calibrated", "redis": True,
                                  "cmd": ["benchmark.dispatch_check", "--peak", "{peak}"], "collect": []},
    "async_check_4w_cpus": {"slug": "step15_asenkron_mimari", "axes": "limited", "redis": True, "workers": (4, 0),
                            "cmd": ["benchmark.async_check", "4w"], "collect": ["step15_async_report_4w.json"]},
}
# Çalışma sırası: kısa ve belirlenimci işler önce (bir sorun erken görünsün), uzun ölçümler sonra
ORDER = ["pytest", "offline_eval", "cpp_check", "api_latency", "api_examples", "verification_cost", "async_check_4w",
         "async_check_1w", "latency_breakdown", "warm_up", "worker_pool_check", "verification_check", "engine_compare",
         "async_check_4w_cpus", "dispatch_check", "threshold_search", "pipeline_determinism",
         "dispatch_check_calibrated"]


def arm_name(job: str, engine: str, index: str) -> str:
    axes = JOBS[job]["axes"]
    if axes == "full":
        return f"motor_{engine}/indeks_{index}"
    if axes == "index":
        return f"tum_motorlar/indeks_{index}"
    if axes == "engine":
        return f"motor_{engine}/indeksi_kendisi_kurar"
    if axes == "calibrated":
        return f"profil_tepe_{load_config().docker.dispatch_calibrated_peak}/motor_{engine}/indeks_{index}"
    if axes == "limited":
        cpus = load_config().docker.limited_cpus
        return f"cpu_sinirli_{cpus}/motor_{engine}/indeks_{index}"
    return "tek_kol"


def plan(config) -> list[dict]:
    engines, indexes = list(config.docker.engines), list(config.docker.index_variants.to_dict())
    out = []
    for job in ORDER:
        axes = JOBS[job]["axes"]
        if axes == "full":
            combos = [(e, i) for e in engines for i in indexes]
        elif axes == "index":
            combos = [(config.engine.selected, i) for i in indexes]
        elif axes == "engine":
            combos = [(e, "adim20") for e in engines]
        elif axes == "limited":
            combos = [(config.engine.selected, "adim20")]
        elif axes == "calibrated":
            combos = [(e, "t015") for e in engines]
        else:
            combos = [(config.engine.selected, "adim20")]
        for e, i in combos:
            out.append({"job": job, "engine": e, "index": i, "arm": arm_name(job, e, i),
                        "cpus": config.docker.limited_cpus if axes == "limited" else None,
                        "id": f"{job}__{arm_name(job, e, i).replace('/', '__')}"})
    return out


# --------------------------------------------------------------------------- yapılandırma varyantları
def variant_config(engine: str, index: str):
    """Motor + indeks varyantının config'i (bellekte) ve o varyantın artifacts klasörü."""
    cfg = load_config()
    cfg.engine.selected = engine
    over = getattr(cfg.docker.index_variants, index).to_dict()
    for k, v in over.items():
        sec = cfg.cache if k.startswith("margin_gate") else cfg.kdtree
        setattr(sec, k, v)
    if index != "adim20":
        cfg.paths.artifacts_dir = str(VARIANTS_DIR / index)
        cfg.paths.redis_dir = str(VARIANTS_DIR / index / "redis")
        cfg.paths.workers_dir = str(VARIANTS_DIR / index / "workers")
    return cfg


def write_cfg(engine: str, index: str) -> Path:
    path = Path("/tmp") / f"fastxai_{engine}_{index}.yaml"
    write_variant(variant_config(engine, index), path)
    return path


def _run(argv, env, log) -> int:
    log.write(f"\n$ {' '.join(argv)}\n")
    log.flush()
    return subprocess.run(argv, cwd=CODE_DIR, env=env, stdout=log, stderr=subprocess.STDOUT).returncode


def prepare() -> dict:
    """İndeks varyantlarını (adim20 dışındakiler) konteynerde, AYNI kodla kurar: indeks → kapı seçimi (val) →
    çevrimdışı değerlendirme (test). Kalıcı volume'a yazar; varsa yeniden kurmaz."""
    base = load_config()
    out = {}
    for index in base.docker.index_variants.to_dict():
        if index == "adim20":
            continue
        d = VARIANTS_DIR / index
        done = d / ".prepared.json"
        if done.exists():
            out[index] = json.loads(done.read_text())
            continue
        d.mkdir(parents=True, exist_ok=True)
        (d / "reports").mkdir(exist_ok=True)
        art = base.path("artifacts_dir")
        for item in SHARED_ITEMS:
            dst = d / item
            if dst.exists() or dst.is_symlink():
                dst.unlink() if not dst.is_dir() or dst.is_symlink() else shutil.rmtree(dst)
            dst.symlink_to(art / item)
        env = dict(os.environ, FASTXAI_CONFIG=str(write_cfg(base.engine.selected, index)))
        t0 = time.time()
        with open(d / "prepare.log", "w") as log:
            for mod in ("app.core.index_builder", "benchmark.gate_selection", "benchmark.offline_eval"):
                rc = _run([sys.executable, "-m", mod] + (["test"] if mod.endswith("offline_eval") else []), env, log)
                if rc != 0:
                    raise SystemExit(f"{index}: {mod} başarısız (günlük: {d / 'prepare.log'})")
        sel = json.loads((d / "reports" / "gate_selection.json").read_text())["selected"]
        want = getattr(base.docker.index_variants, index).to_dict()
        gates = {k: sel[k]["gate"] for k in ("accept", "reject")}
        if gates != {"accept": want["margin_gate_accept"], "reject": want["margin_gate_reject"]}:
            raise SystemExit(f"{index}: kapı seçimi config'le uyuşmuyor: {gates}")
        info = {"index": index, "gates_reselected": gates, "seconds": round(time.time() - t0, 1),
                "built_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        done.write_text(json.dumps(info, indent=2))
        out[index] = info
    return out


# --------------------------------------------------------------------------- koşullar
def container_info() -> dict:
    def read(p):
        try:
            return Path(p).read_text().strip()
        except OSError:
            return None
    cpu_max = read("/sys/fs/cgroup/cpu.max")
    mem_max = read("/sys/fs/cgroup/memory.max")
    try:
        from app.core.kdtree_cpp import build_info
        cpp = build_info()
    except ImportError:
        cpp = None
    meminfo = read("/proc/meminfo") or ""
    total_kb = next((int(line.split()[1]) for line in meminfo.splitlines() if line.startswith("MemTotal")), None)
    return {"platform": platform.platform(), "machine": platform.machine(), "python": platform.python_version(),
            "nproc_visible": os.cpu_count(), "cgroup_cpu_max": cpu_max, "cgroup_memory_max": mem_max,
            "vm_memory_gb": round(total_kb / 2 ** 20, 2) if total_kb else None, "cpp": cpp,
            "redis_server": subprocess.run(["redis-server", "--version"], capture_output=True, text=True).stdout.strip(),
            "image": os.environ.get("FASTXAI_IMAGE_ID"), "host": "Apple M1, 8 GB (Docker Desktop VM)"}


# --------------------------------------------------------------------------- işler
def run_job(job: str, engine: str, index: str) -> dict:
    spec = JOBS[job]
    arm = arm_name(job, engine, index)
    from benchmark.report_style import RESULTS_DIR
    runs_dir = RESULTS_DIR / "_kosumlar"
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_id = f"{job}__{arm.replace('/', '__')}"
    cfg_path = write_cfg(engine, index)
    env = dict(os.environ, FASTXAI_CONFIG=str(cfg_path), FASTXAI_RESULTS_ARM=arm)
    os.environ.update({"FASTXAI_CONFIG": str(cfg_path), "FASTXAI_RESULTS_ARM": arm})
    cfg = load_config(cfg_path)
    t0 = time.time()
    rc = 0
    with open(runs_dir / f"{run_id}.log", "w") as log:
        try:
            if spec.get("redis"):
                rc |= _run([sys.executable, "-m", "app.tasks.redis_local", "start"], env, log)
            if spec.get("workers"):
                n, m = spec["workers"]
                rc |= _run([sys.executable, "-m", "app.tasks.workers_local", "start", str(n), str(m), "--no-dispatch"], env, log)
            if job == "pytest":
                rc |= _run_pytest(arm, env, log)
            elif job == "pipeline_determinism":
                rc |= _pipeline_determinism(arm, env, log)
            else:
                cmd = [c.replace("{peak}", str(cfg.docker.dispatch_calibrated_peak)) for c in spec["cmd"]]
                rc |= _run([sys.executable, "-m", *cmd], env, log)
        finally:
            if spec.get("redis"):
                _run([sys.executable, "-m", "app.tasks.workers_local", "stop"], env, log)
                _run([sys.executable, "-m", "app.tasks.redis_local", "stop"], env, log)
    # export_results deseni: artifacts/reports → kolun data/ klasörü
    from benchmark.report_style import step_dirs
    data = step_dirs(spec["slug"])["data"]
    for name in spec["collect"]:
        src = cfg.path("artifacts_dir") / "reports" / name
        if src.exists():
            dst = data / (("step13_" + name) if spec["slug"].startswith("step13") and not name.startswith("step13") else name)
            if dst.suffix == ".csv" and src.stat().st_size > 5 * 2 ** 20:
                import gzip
                with open(src, "rb") as f_in, gzip.open(str(dst) + ".gz", "wb", compresslevel=9) as f_out:
                    shutil.copyfileobj(f_in, f_out)
            else:
                shutil.copyfile(src, dst)
        else:
            rc |= 1
    if spec.get("report") and rc == 0:
        from benchmark.generate_reports import REPORTS
        REPORTS[spec["report"]]()
    meta = {"id": run_id, "job": job, "engine": engine, "index": index, "arm": arm, "slug": spec["slug"],
            "returncode": rc, "seconds": round(time.time() - t0, 1), "started": time.strftime("%Y-%m-%d %H:%M:%S",
                                                                                              time.localtime(t0)),
            "container": container_info(), "config": {"engine": cfg.engine.selected,
                                                       "dual_threshold": cfg.kdtree.dual_threshold,
                                                       "threshold_squared": {k: cfg.threshold_squared(k, 10)
                                                                             for k in ("accept", "reject")},
                                                       "gates": {k: getattr(cfg.cache, f"margin_gate_{k}")
                                                                 for k in ("accept", "reject")}},
            "git_commit": os.environ.get("FASTXAI_GIT_COMMIT"), "git_uncommitted_changes":
                os.environ.get("FASTXAI_GIT_DIRTY") == "1"}
    (runs_dir / f"{run_id}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


def _run_pytest(arm, env, log) -> int:
    from benchmark.report_style import step_dirs
    d = step_dirs("testler")["data"]
    rcs = {}
    for name, extra in (("cpp", {}), ("cpp_kapali", {"FASTXAI_USE_CPP": "0"})):
        e = dict(env, **extra)
        e.pop("FASTXAI_CONFIG", None)                       # testler kendi config'lerini kurar
        e.pop("FASTXAI_RESULTS_DIR", None)                  # rapor testleri yerel düzeni bekler
        e.pop("FASTXAI_RESULTS_ARM", None)
        rcs[name] = _run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/",
                          f"--junitxml={d / f'pytest_{name}.xml'}"], e, log)
    return int(any(rcs.values()))


def _pipeline_determinism(arm, env, log) -> int:
    """Boru hattını (adım 1–5, 7, 8, 11, 13) konteynerde SIFIRDAN, ayrı bir artifacts klasörüne üretir ve host'un
    artifact'larıyla bayt / bit düzeyinde karşılaştırır (platform belirlenimciliği; kullanıcı kararı)."""
    import hashlib

    import numpy as np
    import pandas as pd
    from benchmark.report_style import step_dirs
    base = load_config()
    work = Path("/tmp/pipeline_artifacts")
    shutil.rmtree(work, ignore_errors=True)
    base.paths.artifacts_dir = str(work)
    cfg_path = Path("/tmp/fastxai_pipeline.yaml")
    write_variant(base, cfg_path)
    e = dict(env, FASTXAI_CONFIG=str(cfg_path))
    steps = ["app.pipeline.data_loading", "app.pipeline.splitting", "app.pipeline.preprocessing",
             "app.models.xgboost_model", "app.models.decision", "app.pipeline.feature_selection",
             "app.pipeline.normalization", "app.core.index_builder", "benchmark.gate_selection", "benchmark.offline_eval"]
    timings, rc = {}, 0
    for mod in steps:
        if mod.endswith("offline_eval"):
            # Linux'ta eğitilen model farklıysa kapılar da farklı seçilir (adım 21 bulgusu): çevrimdışı değerlendirme o
            # boru hattının KENDİ val seçimiyle koşulur (offline_eval config ↔ gate_selection.json tutarlılığını denetler)
            sel = json.loads((work / "reports" / "gate_selection.json").read_text())["selected"]
            base.cache.margin_gate_accept, base.cache.margin_gate_reject = sel["accept"]["gate"], sel["reject"]["gate"]
            write_variant(base, cfg_path)
        t0 = time.time()
        r = _run([sys.executable, "-m", mod] + (["test"] if mod.endswith("offline_eval") else []), e, log)
        timings[mod] = round(time.time() - t0, 1)
        if r != 0:
            rc = r
            break
    host = load_config().path("artifacts_dir")
    rows = []

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None

    for rel in sorted({str(p.relative_to(host)) for p in host.rglob("*") if p.is_file() and p.parts[len(host.parts)]
                       in ("model", "splits", "index") or p.name in ("preprocessor.json", "scaler_bounds.json",
                                                                     "selected_features.json")}):
        a, b = host / rel, work / rel
        row = {"file": rel, "sha_host": sha(a), "sha_docker": sha(b)}
        row["bytes_equal"] = row["sha_host"] == row["sha_docker"]
        if not row["bytes_equal"] and a.suffix == ".npz" and b.exists():
            za, zb = np.load(a), np.load(b)
            row["arrays_equal"] = all(np.array_equal(za[k], zb[k], equal_nan=True) for k in za.files)
        rows.append(row)
    for name in ("results_offline_test.csv",):
        a, b = host / "reports" / name, work / "reports" / name
        if a.exists() and b.exists():
            da = pd.read_csv(a, float_precision="round_trip")
            db = pd.read_csv(b, float_precision="round_trip")
            rows.append({"file": f"reports/{name}", "sha_host": sha(a), "sha_docker": sha(b),
                         "bytes_equal": sha(a) == sha(b), "frames_equal": bool(da.equals(db))})
    d = step_dirs("platform_belirlenimcilik")["data"]
    pd.DataFrame(rows).to_csv(d / "step21_pipeline_files.csv", index=False)
    mv = {}
    for root, key in ((host, "host"), (work, "docker")):
        f = root / "model" / "model_meta.json"
        if not f.exists():
            f = next(iter(sorted((root / "model").glob("*.json"))), None)
        mv[key] = json.loads(f.read_text()) if f else None
    evals = {}
    for root, key in ((host, "host"), (work, "docker")):
        f = root / "reports" / "step13_offline_eval.json"
        g = root / "reports" / "gate_selection.json"
        if f.exists():
            r_ = json.loads(f.read_text())
            evals[key] = {"rates": r_.get("rates"), "served": r_.get("served"),
                          "gates": {k: v["gate"] for k, v in json.loads(g.read_text())["selected"].items()
                                    if k in ("accept", "reject")} if g.exists() else None}
    (d / "step21_pipeline.json").write_text(json.dumps({"returncode": rc, "seconds": timings, "steps": steps,
                                                       "model_meta": mv, "offline_eval": evals},
                                                      indent=2, ensure_ascii=False, default=str))
    return rc


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if cmd == "plan":
        print(json.dumps(plan(load_config()), indent=1, ensure_ascii=False))
    elif cmd == "prepare":
        print(json.dumps(prepare(), indent=1, ensure_ascii=False))
    elif cmd == "run":
        m = run_job(*sys.argv[2:5])
        print(json.dumps({k: m[k] for k in ("id", "returncode", "seconds")}, ensure_ascii=False))
        sys.exit(m["returncode"])
    else:
        sys.exit("kullanım: python -m benchmark.docker_suite plan|prepare|run <iş> <motor> <indeks>")
