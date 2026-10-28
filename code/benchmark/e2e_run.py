"""Adım 23 — Uçtan uca uzun koşumun İSTEMCİSİ (spec §7.3; K28). İstemci konteynerinde çalışır (host yöneticisi:
benchmark/e2e_compare.py).

    python -m benchmark.e2e_run <çıktı_klasörü> --profile '<json>' [--procs 2] [--collect_max_s 1100]

Profil (K28 #1, kullanıcı kararı): döngülerden oluşur; her döngü [durgun_önce sn, tepe sn, durgun_sonra sn]; durgunda
hız sabit (`low`), tepede yumuşak (yükseltilmiş kosinüs) tümsek low → peak → low. Gönderim zamanları hız eğrisinin
integraliyle belirlenimci (açık döngü: yanıt beklenmez).

Neden adım 22'nin istemcisi (run_tests.py) değil:
  - 2 saatte sistem başına ~1,3 milyon istek: satırlar bellekte tutulmaz, parça parça diske yazılır;
  - sonuç kaydı TTL'i ölçümde 20 dk (K28 #3): sunucu zaman damgaları (acil sonucun ve doğrulamanın bitişi) koşum
    SONUNDA değil, koşum BOYUNCA toplanır. Her istek için broker'daki kayda geri çekilen aralıklarla bakılır
    (1, 2, 4 … en çok 30 sn), gereken alan yazılınca satır kesinleşir; `collect_max_s`'ye kadar yazılmazsa
    `resolved = 0` ile kaydedilir (veri kaybı değil, ölçülen bir sonuç: o kadar sürede doğrulanmadı).
  - anlık görüntüler 1 sn'de bir (spec 30 sn ister; 30 sn'lik pencereler bundan özetlenir), VM belleği dahil.

Çıktılar: requests_p<i>.csv.gz (süreç başına; gzip üyeleri art arda eklenir), snapshots.csv, client.json.
"""
import asyncio
import gzip
import io
import json
import math
import multiprocessing as mp
import os
import sys
import threading
import time
from pathlib import Path

import pandas as pd

from benchmark.run_tests import Conn, load_payloads, parse_response

COLLECT_BACKOFF = (1.0, 2.0, 4.0, 8.0, 15.0, 30.0)     # kayda bakma aralıkları (sn); sonuncusu tekrarlanır
FLUSH_S = 5.0
COLUMNS = ["proc", "i", "cycle", "phase", "sched_t", "sent_t", "t_first", "retried", "http", "request_id", "stage0",
           "decision", "probability", "tree_kind", "served_reason", "verification_status0", "verification_priority",
           "server_total_ms", "inline_treeshap_ms", "need", "resolved", "checks", "final_status", "final_completed_at",
           "urgent_treeshap_ms", "urgent_queue_wait_ms", "verification_status", "verified_at", "verify_batch_size",
           "top1_changed"]


# ======================================================================== profil
def profile_total(profile: dict) -> float:
    """Profilin gönderim süresi (sn)."""
    if profile.get("kind") == "constant":
        return float(profile["duration"])
    return profile["n_cycles"] * sum(profile["cycle"])


def rate_at(profile: dict, t: float) -> tuple[float, int, str]:
    """t (sn, koşum başından) anındaki hız, döngü no ve aşama adı.

    Profil türleri:
      - döngülü (varsayılan, K28): [durgun_önce, tepe, durgun_sonra]; tepe yükseltilmiş kosinüs tümsek;
        `shape: "plateau"` ve `ramp` (sn) verilirse tepe = kosinüs yükseliş (ramp) + düz tepe + kosinüs iniş (ramp) (K30 #5);
      - `kind: "constant"` (K30 #3, yük taraması): sabit `rate`, `duration` sn; ilk `warmup` sn "isinma", sonrası "olcum".
    """
    if profile.get("kind") == "constant":
        return float(profile["rate"]), 0, ("isinma" if t < profile.get("warmup", 0.0) else "olcum")
    pre, peak_s, post = profile["cycle"]
    L = pre + peak_s + post
    k = int(t // L)
    u = t - k * L
    lo, hi = profile["low"], profile["peak"]
    if u < pre:
        return lo, k, "durgun_once"
    if u < pre + peak_s:
        if profile.get("shape") == "plateau":
            ramp, v = float(profile["ramp"]), u - pre
            if v < ramp:
                f = 0.5 * (1 - math.cos(math.pi * v / ramp))
            elif v > peak_s - ramp:
                f = 0.5 * (1 - math.cos(math.pi * (peak_s - v) / ramp))
            else:
                f = 1.0
            return lo + (hi - lo) * f, k, "tepe"
        x = (u - pre) / peak_s
        return lo + (hi - lo) * 0.5 * (1 - math.cos(2 * math.pi * x)), k, "tepe"
    return lo, k, "durgun_sonra"


def iter_schedule(profile: dict):
    """Belirlenimci gönderim zamanları (üreteç; 1,3 milyon satırlık liste bellekte tutulmaz): hız eğrisinin
    integrali her 1'e ulaştığında bir istek. Döner: (t_rel, döngü, aşama)."""
    total = profile_total(profile)
    t, acc, dt, n = 0.0, 0.0, 0.001, 0
    steps = int(round(total / dt))
    for j in range(steps):
        t = j * dt
        r, k, ph = rate_at(profile, t)
        acc += r * dt
        while acc >= 1.0:
            yield t, k, ph
            acc -= 1.0


def build_schedule(profile: dict) -> list[tuple[float, int, str]]:
    return list(iter_schedule(profile))


def count_schedule(profile: dict) -> int:
    return sum(1 for _ in iter_schedule(profile))


# ======================================================================== istek süreci
class Sink:
    """Satırları bellekte biriktirip FLUSH_S'de bir gzip üyesi olarak dosyaya ekler (bellek sınırlı kalır)."""

    def __init__(self, path: Path):
        self.path, self.rows, self.n, self.t_flush = path, [], 0, time.time()

    def add(self, row: dict):
        self.rows.append(row)
        if time.time() - self.t_flush >= FLUSH_S:
            self.flush()

    def flush(self):
        self.t_flush = time.time()
        if not self.rows:
            return
        buf = io.StringIO()
        pd.DataFrame(self.rows, columns=COLUMNS).to_csv(buf, index=False, header=self.n == 0, float_format="%.6f")
        with open(self.path, "ab") as f:
            f.write(gzip.compress(buf.getvalue().encode()))
        self.n += len(self.rows)
        self.rows = []


class Collector:
    """Sunucu zaman damgalarını kayıt silinmeden (TTL) toplar. need = "final" (acil hat) ya da "verification"."""

    def __init__(self, prefix: str, sink: Sink, collect_max_s: float):
        import redis.asyncio as aioredis
        self.r = aioredis.Redis.from_url(os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0"))
        self.prefix, self.sink, self.max_s = prefix, sink, collect_max_s
        self.waiting: dict[str, list] = {}      # rid → [satır, sonraki bakış zamanı, bakış sayısı]
        self.stop = False
        self.stop_deadline = float("inf")

    def add(self, row: dict):
        self.waiting[row["request_id"]] = [row, time.time() + COLLECT_BACKOFF[0], 0]

    def _finish(self, row: dict, fin, ver, resolved: int):
        from app.tasks.serialization import unpackb
        row["resolved"] = resolved
        if fin:
            f = unpackb(fin)
            tm = f.get("timings_ms") or {}
            row.update({"final_status": f.get("status"), "final_completed_at": f.get("completed_at"),
                        "urgent_treeshap_ms": tm.get("treeshap"), "urgent_queue_wait_ms": tm.get("queue_wait")})
        if ver:
            v = unpackb(ver)
            row.update({"verification_status": v.get("status"), "verified_at": v.get("completed_at"),
                        "verify_batch_size": v.get("batch_size"),
                        "top1_changed": (v.get("discrepancy") or {}).get("top1_changed")})
        self.sink.add(row)

    async def run(self):
        while True:
            await asyncio.sleep(0.2)
            now = time.time()
            due = [rid for rid, w in self.waiting.items() if w[1] <= now]
            if self.stop and not self.waiting:
                return
            for i in range(0, len(due), 2000):
                chunk = due[i:i + 2000]
                pipe = self.r.pipeline(transaction=False)
                for rid in chunk:
                    pipe.hmget(self.prefix + rid, "final", "verification")
                try:
                    res = await pipe.execute()
                except Exception:                      # broker geçici olarak yanıt vermezse sonraki turda
                    continue
                now = time.time()
                for rid, (fin, ver) in zip(chunk, res):
                    w = self.waiting[rid]
                    row = w[0]
                    w[2] += 1
                    row["checks"] = w[2]
                    done = fin if row["need"] == "final" else ver
                    if done:
                        self.waiting.pop(rid)
                        self._finish(row, fin, ver, 1)
                    elif now - row["t_first"] >= self.max_s or (self.stop and now >= self.stop_deadline):
                        self.waiting.pop(rid)
                        self._finish(row, fin, ver, 0)
                    else:
                        w[1] = now + COLLECT_BACKOFF[min(w[2], len(COLLECT_BACKOFF) - 1)]


async def open_proc(pid: int, procs: int, profile: dict, t0: float, payloads: list[bytes], offset: int, out_dir: Path,
                    prefix: str, collect_max_s: float, drain_max_s: float, request_timeout: float | None = None):
    sink = Sink(out_dir / f"requests_p{pid}.csv.gz")
    col = Collector(prefix, sink, collect_max_s)
    ct = asyncio.create_task(col.run())
    free: list[Conn] = []
    n_pay = len(payloads)
    tasks = set()

    async def fire(i: int, t_sched: float, cycle: int, phase: str):
        conn = free.pop() if free else Conn()
        body = payloads[(offset + i) % n_pay]
        t_send = time.time()
        row = {"proc": pid, "i": i, "cycle": cycle, "phase": phase, "sched_t": t_sched, "sent_t": t_send}
        try:
            if request_timeout:
                status, data = await asyncio.wait_for(conn.post("/predict-and-explain", body), request_timeout)
            else:
                status, data = await conn.post("/predict-and-explain", body)
            row.update({"t_first": time.time(), "retried": conn.retried, **parse_response(status, data)})
            free.append(conn)
        except asyncio.TimeoutError:                       # K30 #8: süresinde yanıt yok → "işlenemedi" (http −2)
            conn.close()
            row.update({"t_first": time.time(), "retried": conn.retried, "http": -2})
        except (ConnectionError, asyncio.IncompleteReadError, OSError):
            conn.close()
            row.update({"t_first": time.time(), "retried": conn.retried, "http": -1})
        st, vs = row.get("stage0"), row.get("verification_status0")
        row["need"] = "final" if st == "pending" else ("verification" if (st == "preliminary" and vs == "queued")
                                                       else "")
        if row["need"]:
            col.add(row)
        else:
            row["resolved"] = 1
            sink.add(row)

    i = -1
    for g, (t_rel, cycle, phase) in enumerate(iter_schedule(profile)):
        if g % procs != pid:                       # süreç pid, genel sıranın her procs'uncusunu gönderir
            continue
        i += 1
        t_sched = t0 + t_rel
        d = t_sched - time.time()
        if d > 0:
            await asyncio.sleep(d)
        t = asyncio.create_task(fire(i, t_sched, cycle, phase))
        tasks.add(t)
        t.add_done_callback(tasks.discard)
    if tasks:
        await asyncio.gather(*list(tasks))
    for c in free:
        c.close()
    col.stop, col.stop_deadline = True, time.time() + drain_max_s      # bekleyenler: en çok drain_max_s daha
    await ct
    sink.flush()


def _proc_main(pid, args, q):
    try:
        import uvloop
        uvloop.install()
    except ImportError:
        pass
    payloads = load_payloads()
    asyncio.run(open_proc(pid, args["procs"], args["profile"], args["t0"], payloads, args["offset"], Path(args["out_dir"]),
                          args["prefix"], args["collect_max_s"], args["drain_max_s"], args.get("request_timeout")))
    q.put(pid)


# ======================================================================== anlık görüntüler (1 sn)
def meminfo() -> dict:
    """Docker VM'nin belleği: konteynerde /proc/meminfo VM çekirdeğinin değerlerini gösterir."""
    out = {}
    try:
        for ln in open("/proc/meminfo"):
            k, v = ln.split(":", 1)
            if k in ("MemTotal", "MemAvailable", "MemFree", "Cached"):
                out["vm_" + k.lower() + "_mb"] = round(int(v.split()[0]) / 1024, 1)
    except OSError:
        pass
    return out


def snapshot_loop(stop: threading.Event, path: Path, interval: float = 1.0):
    import redis
    from app.config import load_config
    from app.tasks.verification import pending_keys, read_ticks
    cfg = load_config()
    r = redis.Redis.from_url(os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0"))
    keys = pending_keys(cfg)
    first = True
    while not stop.is_set():
        t = time.time()
        row = {"t": t}
        try:
            p = r.pipeline(transaction=False)
            p.llen(cfg.queues.urgent_name)
            p.llen(cfg.queues.verify_name)
            for k in keys:
                p.zcard(k)
            p.info("memory")
            p.info("persistence")
            p.info("stats")
            p.dbsize()
            res = p.execute()
            u, v = res[0], res[1]
            pend = res[2:2 + len(keys)]
            mem, pers, st, dbs = res[2 + len(keys):]
            row.update({"urgent_depth": u, "verify_depth": v, "pending_verify": int(sum(pend)),
                        "pending_near": int(pend[0]) if len(keys) > 1 else 0,
                        "broker_used_mb": round(mem["used_memory"] / 2**20, 2),
                        "broker_rss_mb": round(mem["used_memory_rss"] / 2**20, 2),
                        "broker_maxmemory_mb": round(mem["maxmemory"] / 2**20, 1), "broker_keys": dbs,
                        "aof_current_size": pers.get("aof_current_size"),
                        "aof_rewrite_in_progress": pers.get("aof_rewrite_in_progress"),
                        "total_forks": st.get("total_forks"), "rejected_connections": st.get("rejected_connections"),
                        "expired_keys": st.get("expired_keys")})
            tk = read_ticks(r, cfg, count=1)
            if tk:
                row.update({"tick_ts": tk[0]["ts"], "tick_backpressure": tk[0].get("backpressure"),
                            "tick_fresh": tk[0].get("fresh"), "tick_fresh_near": tk[0].get("fresh_near")})
        except Exception as e:
            row["error"] = str(e)[:80]
        row.update(meminfo())
        pd.DataFrame([row]).to_csv(path, mode="a", header=first, index=False)
        first = False
        stop.wait(max(0.0, interval - (time.time() - t)))


# ======================================================================== koşum
def run(out_dir: Path, profile: dict, procs: int = 2, collect_max_s: float = 1100.0, drain_max_s: float = 900.0,
        request_timeout: float | None = None) -> dict:
    from app.config import load_config
    cfg = load_config()
    out_dir.mkdir(parents=True, exist_ok=True)
    n_sched = count_schedule(profile)
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    t0 = time.time() + 3.0
    ps = []
    for i in range(procs):
        a = {"procs": procs, "profile": profile, "t0": t0, "offset": i * 5003, "out_dir": str(out_dir),
             "prefix": cfg.redis.result_key_prefix, "collect_max_s": collect_max_s, "drain_max_s": drain_max_s,
             "request_timeout": request_timeout}
        ps.append(ctx.Process(target=_proc_main, args=(i, a, q)))
    for p in ps:                     # önce alt süreçler (fork), sonra iş parçacığı
        p.start()
    stop = threading.Event()
    th = threading.Thread(target=snapshot_loop, args=(stop, out_dir / "snapshots.csv"), daemon=True)
    th.start()
    t_sent_end = t0 + profile_total(profile)
    for p in ps:
        p.join()
    stop.set()
    th.join()
    summ = {"t0": t0, "t_sent_end": t_sent_end, "t_end": time.time(), "n_scheduled": n_sched, "procs": procs,
            "profile": profile, "collect_max_s": collect_max_s, "drain_max_s": drain_max_s,
            "request_timeout": request_timeout,
            "exit_codes": [p.exitcode for p in ps]}
    (out_dir / "client.json").write_text(json.dumps(summ, indent=1))
    return summ


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[0])
    opts = dict(zip([k.lstrip("-") for k in a[1::2]], a[2::2]))
    rt = float(opts["request_timeout"]) if opts.get("request_timeout") else None
    print(json.dumps(run(out, json.loads(opts["profile"]), int(opts.get("procs", 2)),
                         float(opts.get("collect_max_s", 1100)), float(opts.get("drain_max_s", 900)), rt)))
