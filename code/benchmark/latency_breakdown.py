"""Adım 15 eki — "pending" yanıt süresinin (1,5–5,7 ms gözlemi) bileşenlerine ayrılması.

Soru: Sunulamayan isteğin ilk yanıtındaki 1,5–5,7 ms bir hata mı, yoksa yoğunluktan (aynı makinedeki
süreçlerin CPU / Redis paylaşımı) kaynaklanan bir bekleme mi?

Yöntem: aynı küçük test kümesi (sunulamayan N başvuru) farklı koşullarda servisten geçirilir; her
istek için şu süreler ayrı ayrı kaydedilir:
  • servisin kendi aşamaları (önişleme, karar, önbellek araması, dedup, kayıt + kuyruğa atma)
  • her Redis komutunun istemci tarafı gidiş-dönüş süresi (redis-py execute_command / pipeline)
  • Celery send_task süresi ve bunun içindeki Redis olmayan kısım (kombu/Celery Python kodu)
  • Python çöp toplayıcısının (gc) istek sırasında çalışıp çalışmadığı ve süresi
  • Redis sunucusunun komut başına kendi işlem süresi (INFO commandstats farkı)
Koşullar: soğuk başlangıç · worker kapalı (arka arkaya / aralıklı) · 4 worker açık (arka arkaya /
aralıklı). Dedup kapalı (her istek gerçekten kuyruğa gitsin).

Önce: python -m app.tasks.redis_local start   (worker'ları betik kendisi açıp kapatır)
Çalıştırma: .venv/bin/python -m benchmark.latency_breakdown        (bütün koşullar)
            .venv/bin/python -m benchmark.latency_breakdown cold   (ısıtma açık/kapalı soğuk başlangıç)
Çıktı: artifacts/reports/step15_latency_breakdown.json, step15_warm_up.json
"""
import gc
import json
import logging
import time
from collections import defaultdict

import numpy as np
import redis

from app.config import load_config

log = logging.getLogger(__name__)

# ------------------------------------------------------------------ ölçüm kancaları
_cur: dict | None = None            # o anda işlenen isteğin ölçüm kaydı


def _rec(key: str, dt: float, cmd: str | None = None):
    if _cur is None:
        return
    _cur[key] = _cur.get(key, 0.0) + dt
    if cmd is not None:
        _cur.setdefault("redis_cmds", []).append((cmd, dt * 1e3))


def install_hooks():
    orig_exec = redis.client.Redis.execute_command
    orig_pipe = redis.client.Pipeline.execute

    def exec_command(self, *args, **kw):
        if isinstance(self, redis.client.Pipeline):           # pipeline içi komutlar kuyruklanır, ölçülmez
            return orig_exec(self, *args, **kw)
        t = time.perf_counter()
        try:
            return orig_exec(self, *args, **kw)
        finally:
            _rec("redis_ms", time.perf_counter() - t, str(args[0]))

    def pipe_execute(self, *args, **kw):
        names = "+".join(str(c[0][0]) for c in self.command_stack)
        t = time.perf_counter()
        try:
            return orig_pipe(self, *args, **kw)
        finally:
            _rec("redis_ms", time.perf_counter() - t, f"PIPELINE({names})")

    redis.client.Redis.execute_command = exec_command
    redis.client.Pipeline.execute = pipe_execute

    def gc_cb(phase, info):
        if _cur is None:
            return
        if phase == "start":
            _cur["_gc_t"] = time.perf_counter()
        elif "_gc_t" in _cur:
            _rec("gc_ms", time.perf_counter() - _cur.pop("_gc_t"))
            _cur["gc_gen"] = max(_cur.get("gc_gen", -1), info["generation"])
    gc.callbacks.append(gc_cb)


def wrap_service(svc):
    """Servisin kayıt ve kuyruğa atma adımlarını ayrı ayrı zamanla (davranış değişmez)."""
    orig_put, orig_send = svc.store.put, svc.celery.send_task

    def put(*a, **k):
        t = time.perf_counter()
        try:
            return orig_put(*a, **k)
        finally:
            _rec("store_put_ms", time.perf_counter() - t)

    def send(*a, **k):
        t = time.perf_counter()
        before = (_cur or {}).get("redis_ms", 0.0)
        try:
            return orig_send(*a, **k)
        finally:
            dt = time.perf_counter() - t
            _rec("send_task_ms", dt)
            if _cur is not None:
                _cur["send_task_redis_ms"] = (_cur.get("redis_ms", 0.0) - before) * 1e3
    svc.store.put, svc.celery.send_task = put, send


# ------------------------------------------------------------------ çalıştırma
def commandstats(client) -> dict:
    return {k: dict(v) for k, v in client.info("commandstats").items()}


def server_usec_per_call(before: dict, after: dict) -> dict:
    out = {}
    for k, v in after.items():
        b = before.get(k, {"calls": 0, "usec": 0})
        n = v["calls"] - b["calls"]
        if n > 0:
            out[k.replace("cmdstat_", "")] = {"calls": n, "usec_per_call": round((v["usec"] - b["usec"]) / n, 2)}
    return out


def wait_gap(gap_s: float, spin: bool) -> None:
    """spin=True: CPU'yu meşgul ederek bekle (çekirdek boşa düşmez); False: sleep (çekirdek boşta kalır)."""
    if spin:
        end = time.perf_counter() + gap_s
        while time.perf_counter() < end:
            pass
    else:
        time.sleep(gap_s)


def run(svc, payloads, gap_s: float, label: str, spin: bool = False) -> dict:
    global _cur
    rows = []
    broker = svc.store.r
    cs0 = commandstats(broker)
    for f in payloads:
        _cur = {}
        t = time.perf_counter()
        body = svc.predict_and_explain(f)
        wall = (time.perf_counter() - t) * 1e3
        r, _cur = _cur, None
        r.pop("_gc_t", None)
        for k in ("store_put_ms", "send_task_ms", "redis_ms", "gc_ms"):
            r[k] = r.get(k, 0.0) * 1e3
        r.update({"wall_ms": wall, "stage": body["explanation"]["stage"], **{f"svc_{k}": v for k, v in body["timings_ms"].items()}})
        r["send_task_python_ms"] = r["send_task_ms"] - r.get("send_task_redis_ms", 0.0)
        rows.append(r)
        if gap_s:
            wait_gap(gap_s, spin)
    cs1 = commandstats(broker)
    return summarize(rows, label, server_usec_per_call(cs0, cs1))


def pct(a) -> dict:
    a = np.asarray(a, dtype=float)
    return {"p50": round(float(np.percentile(a, 50)), 3), "p95": round(float(np.percentile(a, 95)), 3),
            "p99": round(float(np.percentile(a, 99)), 3), "max": round(float(a.max()), 3)}


def summarize(rows, label, server) -> dict:
    keys = ["wall_ms", "svc_preprocess", "svc_predict", "svc_cache", "svc_dedup", "svc_store_enqueue",
            "store_put_ms", "send_task_ms", "send_task_redis_ms", "send_task_python_ms", "redis_ms", "gc_ms"]
    comp = {k: pct([r.get(k, 0.0) for r in rows]) for k in keys}
    cmd = defaultdict(list)
    for r in rows:
        for name, ms in r.get("redis_cmds", []):
            cmd[name].append(ms)
    n_cmds = [len(r.get("redis_cmds", [])) for r in rows]
    wall = np.array([r["wall_ms"] for r in rows])
    slow_thr = 3.0
    slow = [r for r in rows if r["wall_ms"] > slow_thr]

    def share(rs):
        if not rs:
            return None
        tot = sum(r["wall_ms"] for r in rs)
        other = tot - sum(r["redis_ms"] + r["send_task_python_ms"] + r["gc_ms"] for r in rs)
        return {"n": len(rs), "redis": round(sum(r["redis_ms"] for r in rs) / tot, 3),
                "celery_python": round(sum(r["send_task_python_ms"] for r in rs) / tot, 3),
                "gc": round(sum(r["gc_ms"] for r in rs) / tot, 3), "rest": round(other / tot, 3),
                "with_gc": sum(r["gc_ms"] > 0 for r in rs)}
    worst = sorted(rows, key=lambda r: -r["wall_ms"])[:5]
    return {
        "label": label, "n": len(rows), "stages": sorted({r["stage"] for r in rows}),
        "components_ms": comp,
        "redis_client_ms_by_command": {k: {**pct(v), "calls_per_request": round(len(v) / len(rows), 2)} for k, v in cmd.items()},
        "redis_server_usec_per_call": server,
        "redis_round_trips_per_request": pct(n_cmds),
        "share_over_3ms": round(float((wall > slow_thr).mean()), 4),
        "slow_requests_breakdown": share(slow), "all_requests_breakdown": share(rows),
        "worst5": [{k: round(v, 3) if isinstance(v, float) else v for k, v in r.items() if k != "redis_cmds"}
                   | {"redis_cmds": [(c, round(ms, 3)) for c, ms in r.get("redis_cmds", [])]} for r in worst],
    }


def pure_cpu_control(svc, payloads, gap_s: float = 0.005) -> dict:
    """Redis'siz kontrol: yalnızca XGBoost kararı (inplace_predict) — aynı üç bekleme biçimiyle."""
    X = [svc.transform_row(f)[0] for f in payloads]
    out = {}
    for label, gap, spin in (("arka arkaya", 0.0, False), ("5 ms sleep", gap_s, False), ("5 ms meşgul bekleme", gap_s, True)):
        ts = []
        for x in X:
            t = time.perf_counter()
            svc.booster.inplace_predict(x)
            ts.append((time.perf_counter() - t) * 1e3)
            if gap:
                wait_gap(gap, spin)
        out[label] = pct(ts)
    return out


def main(n: int = 300) -> dict:
    global _cur
    import pandas as pd
    from app.api.service import build_service
    from app.tasks import redis_local, workers_local
    from benchmark.async_check import payloads_from_test

    config = load_config()
    if not all(v["running"] for v in redis_local.status(config).values()):
        raise SystemExit("Redis çalışmıyor: python -m app.tasks.redis_local start")
    workers_local.stop(config)
    install_hooks()
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    allp = payloads_from_test(config, 3 * n)
    P = [f for sid, f in allp if not offline.loc[sid, "is_served"]][:n]          # sunulamayanlar
    S = [f for sid, f in allp if offline.loc[sid, "is_served"]][:n]              # ön açıklama yolu
    broker = redis.Redis.from_url(config.redis.broker_url)

    def fresh_service():
        cfg = load_config()
        cfg.redis.dedup_enabled = False
        svc = build_service(cfg)
        wrap_service(svc)
        return svc

    def clean():
        broker.delete(config.queues.urgent_name)
        for k in broker.scan_iter(config.redis.result_key_prefix + "*", count=1000):
            broker.delete(k)

    out = {"n": n, "machine": "Apple M1 (4 performans + 4 verimlilik çekirdeği), 8 GB", "scenarios": []}

    # 0) soğuk başlangıç: yeni servis, ilk 5 istek
    clean()
    svc = fresh_service()
    cold = []
    for f in P[:5]:
        _cur = {}
        t = time.perf_counter()
        svc.predict_and_explain(f)
        r, _cur = _cur, None
        cold.append({"wall_ms": round((time.perf_counter() - t) * 1e3, 3),
                     "store_put_ms": round(r.get("store_put_ms", 0) * 1e3, 3),
                     "send_task_ms": round(r.get("send_task_ms", 0) * 1e3, 3),
                     "redis_cmds": [(c, round(ms, 3)) for c, ms in r.get("redis_cmds", [])]})
    out["cold_start_first5"] = cold
    for f in P[:50]:                                                   # ısınma
        svc.predict_and_explain(f)

    # 1–2) worker kapalı
    clean()
    out["scenarios"].append(run(svc, P, 0.0, "worker kapalı · arka arkaya"))
    clean()
    out["scenarios"].append(run(svc, P, 0.005, "worker kapalı · 5 ms aralıklı"))
    clean()
    out["scenarios"].append(run(svc, P, 0.005, "worker kapalı · 5 ms aralıklı, meşgul bekleme", spin=True))
    clean()
    out["scenarios"].append(run(svc, S, 0.0, "worker kapalı · ön açıklama yolu (karşılaştırma)"))
    out["pure_cpu_control"] = pure_cpu_control(svc, P)

    # 3–4) 4 worker açık (gerçek TreeSHAP işliyorlar)
    clean()
    workers_local.start(config, 4, 0, dispatcher=False)   # adım 15 koşulu: yalnızca acil hat
    time.sleep(1)
    out["scenarios"].append(run(svc, P, 0.0, "4 worker açık · arka arkaya"))
    time.sleep(1)
    out["scenarios"].append(run(svc, P, 0.005, "4 worker açık · 5 ms aralıklı"))
    time.sleep(1)
    out["scenarios"].append(run(svc, S, 0.0, "4 worker açık · ön açıklama yolu (karşılaştırma)"))
    workers_local.stop(config)
    clean()

    path = config.path("artifacts_dir") / "reports" / "step15_latency_breakdown.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    log.info("yazıldı: %s", path)
    return out


def cold_start_once(warm: bool, n: int = 5) -> dict:
    """Yeni bir süreçte: servis kurulumu (ısıtmalı/ısıtmasız) + ilk n sunulamayan istek."""
    global _cur
    import pandas as pd
    from app.api.service import build_service
    from benchmark.async_check import payloads_from_test
    config = load_config()
    install_hooks()
    offline = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    P = [f for sid, f in payloads_from_test(config, 60) if not offline.loc[sid, "is_served"]][:n]
    cfg = load_config()
    cfg.redis.dedup_enabled = False
    cfg.api.warm_up_connections = warm
    t = time.perf_counter()
    svc = build_service(cfg)
    build_s = time.perf_counter() - t
    wrap_service(svc)
    first = []
    for f in P:
        _cur = {}
        t = time.perf_counter()
        svc.predict_and_explain(f)
        r, _cur = _cur, None
        first.append({"wall_ms": round((time.perf_counter() - t) * 1e3, 3),
                      "send_task_ms": round(r.get("send_task_ms", 0) * 1e3, 3),
                      "store_put_ms": round(r.get("store_put_ms", 0) * 1e3, 3)})
    broker = redis.Redis.from_url(config.redis.broker_url)
    broker.delete(config.queues.urgent_name)
    return {"warm_up": warm, "service_build_s": round(build_s, 3), "warm_up_report": svc.warm_up_report,
            "first_requests": first}


def cold_start_compare(reps: int = 3) -> dict:
    """Isıtmalı ve ısıtmasız soğuk başlangıcı, her biri YENİ bir süreçte, reps kez ölçer."""
    import subprocess
    import sys
    runs = {"off": [], "on": []}
    for _ in range(reps):
        for key, flag in (("off", "0"), ("on", "1")):
            out = subprocess.run([sys.executable, "-m", "benchmark.latency_breakdown", "_cold", flag],
                                 capture_output=True, text=True, check=True)
            runs[key].append(json.loads(out.stdout.strip().splitlines()[-1]))
    config = load_config()
    path = config.path("artifacts_dir") / "reports" / "step15_warm_up.json"
    path.write_text(json.dumps(runs, indent=2, ensure_ascii=False))
    return runs


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "_cold":                 # alt süreç (cold_start_compare)
        logging.disable(logging.CRITICAL)
        print(json.dumps(cold_start_once(sys.argv[2] == "1")))
        raise SystemExit(0)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if len(sys.argv) > 1 and sys.argv[1] == "cold":
        for k, rs in cold_start_compare().items():
            print(f"ısıtma {k}:", [[r["wall_ms"] for r in run["first_requests"]] for run in rs],
                  "kurulum s:", [run["service_build_s"] for run in rs])
        raise SystemExit(0)
    res = main()
    for s in res["scenarios"]:
        c = s["components_ms"]
        print(f"\n== {s['label']}  (n={s['n']}, >3 ms: %{100 * s['share_over_3ms']:.1f})")
        for k in ("wall_ms", "store_put_ms", "send_task_ms", "send_task_redis_ms", "send_task_python_ms", "redis_ms", "gc_ms"):
            print(f"  {k:22s} p50 {c[k]['p50']:7.3f}  p99 {c[k]['p99']:7.3f}  max {c[k]['max']:7.3f}")
        print("  yavaşlarda pay:", s["slow_requests_breakdown"])
    print("\nsaf CPU kontrolü (XGBoost kararı, ms):", res["pure_cpu_control"])
    print("\nsoğuk başlangıç:", [r["wall_ms"] for r in res["cold_start_first5"]])
