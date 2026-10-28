"""Adım 22 — Yük üreteci (spec'in run_tests.py'si; K19, K27 #5–#7). İSTEMCİ konteynerinde çalışır.

    python -m benchmark.run_tests closed <çıktı_klasörü> --users 100 --duration 35 --warmup 5 --procs 2
    python -m benchmark.run_tests open   <çıktı_klasörü> --profile '[["durgun_1", 150, 15], ["tepe", 900, 15], ...]'
    python -m benchmark.run_tests payloads                     # test başvurularını JSON olarak önbelleğe al (bir kez)

Yük modelleri (K27 #6, kullanıcı kararı):
  closed : c sanal kullanıcı; her biri istek atar ve AÇIKLAMASINI ALANA KADAR bekler, sonra yenisini atar. S1'de açıklama
           yanıtın içinde; S3'te ön açıklama sunulduysa yanıtın içinde; "pending" ise acil worker'ın sonucu (final)
           yazılana kadar beklenir. Eşzamanlılığın anlamı üç sistemde aynıdır.
  open   : planlı gönderim zamanları (aşama başına sabit hız, eşit aralık); yanıt beklenmeden gönderilir.
           Tepe/durgunluk profili: tepe CPU ve yük kaydırma (spec §7 madde 9).

"Final yazıldı mı?" bilgisi istemcinin broker Redis'teki sonuç kaydına toplu (pipeline) bakmasıyla alınır (10 ms'de
bir; sistemin kendi akışı değişmez). Neden API ile yoklanmıyor: 500 kullanıcı × 50 GET/sn API'yi ölçülen işin kendisinden
fazla yükler. Bu bir ölçüm kısayoludur; sürelerin kendisi SUNUCU zaman damgalarından (created_at, completed_at,
verification.completed_at) hesaplanır — konteynerler aynı VM saatini paylaşır. Kapalı döngüde yoklama aralığı yalnızca
bir sonraki isteğin ne zaman atılacağını (en fazla +10 ms) etkiler; bu S2/S3 aleyhine küçük bir yanlılıktır.

Çıktılar (<çıktı_klasörü>): requests.csv.gz (her istek), snapshots.csv (0,5 sn'de bir kuyruklar, Redis), client.json.
"""
import asyncio
import json
import math
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

API_HOST = os.environ.get("FASTXAI_API_HOST", "api")
API_PORT = int(os.environ.get("FASTXAI_API_PORT", "8000"))
LOAD_DIR = Path(os.environ.get("FASTXAI_LOAD_DIR", "/work/load"))
POLL_S = 0.010
N_PAYLOADS = 20000


# ======================================================================== istek gövdeleri
def payload_file() -> Path:
    return LOAD_DIR / f"payloads_test_{N_PAYLOADS}.jsonl"


def make_payloads():
    from app.config import load_config
    from benchmark.compose_check import test_payloads
    config = load_config()
    LOAD_DIR.mkdir(parents=True, exist_ok=True)
    rows = test_payloads(config, N_PAYLOADS)
    with open(payload_file(), "w") as f:
        for sk, feats in rows:
            f.write(json.dumps({"features": feats, "application_id": str(sk)}, separators=(",", ":")) + "\n")
    print(f"{len(rows)} gövde yazıldı: {payload_file()}")


def load_payloads() -> list[bytes]:
    with open(payload_file(), "rb") as f:
        return [line.rstrip(b"\n") for line in f]


# ======================================================================== en küçük HTTP/1.1 istemcisi (keep-alive)
class Conn:
    """Adım 23 (D11): sunucunun boşta kapattığı keep-alive bağlantısı yeniden kullanılırsa istek bir kez, TAZE bir
    bağlantıyla yeniden denenir (`retried` = 1). Taze bağlantıda hata → yeniden deneme yok, hata kaydedilir."""

    def __init__(self):
        self.r = self.w = None
        self.n_used = 0                 # bu bağlantıdan tamamlanan istek sayısı (0 = taze)
        self.retried = 0                # son istekte yeniden deneme yapıldı mı

    async def open(self):
        self.r, self.w = await asyncio.open_connection(API_HOST, API_PORT)
        self.n_used = 0

    async def post(self, path: str, body: bytes) -> tuple[int, bytes]:
        self.retried = 0
        reused = self.w is not None and self.n_used > 0
        try:
            out = await self._post(path, body)
        except (ConnectionError, asyncio.IncompleteReadError, OSError):
            if not reused:
                raise
            self.close()
            self.retried = 1
            out = await self._post(path, body)
        self.n_used += 1
        return out

    async def _post(self, path: str, body: bytes) -> tuple[int, bytes]:
        if self.w is None:
            await self.open()
        head = (f"POST {path} HTTP/1.1\r\nHost: {API_HOST}\r\nContent-Type: application/json\r\n"
                f"Content-Length: {len(body)}\r\n\r\n").encode()
        self.w.write(head + body)
        await self.w.drain()
        raw = await self.r.readuntil(b"\r\n\r\n")
        lines = raw.split(b"\r\n")
        status = int(lines[0].split()[1])
        n = 0
        for ln in lines[1:]:
            if ln[:15].lower() == b"content-length:":
                n = int(ln[15:])
        data = await self.r.readexactly(n) if n else b""
        return status, data

    def close(self):
        if self.w is not None:
            self.w.close()
            self.w = None
        self.n_used = 0


def parse_response(status: int, data: bytes) -> dict:
    if status != 200:
        return {"http": status}
    j = json.loads(data)
    e = j.get("explanation") or {}
    tm = j.get("timings_ms") or {}
    return {"http": status, "request_id": j.get("request_id"), "stage0": e.get("stage"),
            "decision": j.get("decision"), "probability": j.get("probability"), "tree_kind": e.get("tree_kind"),
            "served_reason": e.get("served_reason"), "verification_status0": e.get("verification_status"),
            "verification_priority": e.get("verification_priority"), "server_total_ms": tm.get("total"),
            "inline_treeshap_ms": tm.get("treeshap")}


# ======================================================================== "final yazıldı mı?" izleyicisi
class Waiter:
    """Bekleyen request_id'lerin broker'daki kaydında "final" alanı yazılınca ilgili future'ı tamamlar."""

    def __init__(self, prefix: str):
        import redis.asyncio as aioredis
        url = os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0")
        self.r = aioredis.Redis.from_url(url)
        self.prefix = prefix
        self.waiting: dict[str, asyncio.Future] = {}
        self.stop = False

    def wait(self, rid: str) -> asyncio.Future:
        fut = asyncio.get_running_loop().create_future()
        self.waiting[rid] = fut
        return fut

    async def run(self):
        while not self.stop:
            await asyncio.sleep(POLL_S)
            if not self.waiting:
                continue
            ids = list(self.waiting)
            pipe = self.r.pipeline(transaction=False)
            for rid in ids:
                pipe.hexists(self.prefix + rid, "final")
            res = await pipe.execute()
            now = time.time()
            for rid, ok in zip(ids, res):
                if ok:
                    fut = self.waiting.pop(rid)
                    if not fut.done():
                        fut.set_result(now)


# ======================================================================== kapalı döngü
async def closed_proc(pid: int, users: int, t_start: float, t_end: float, payloads: list[bytes], prefix: str,
                      offset: int, out: list):
    waiter = Waiter(prefix)
    wt = asyncio.create_task(waiter.run())
    n_pay = len(payloads)

    async def user(u: int):
        conn = Conn()
        seq = 0
        k = (offset + u * 7919) % n_pay
        while time.time() < t_end:
            body = payloads[k]
            k = (k + 1) % n_pay
            t_send = time.time()
            try:
                status, data = await conn.post("/predict-and-explain", body)
            except (ConnectionError, asyncio.IncompleteReadError, OSError):
                conn.close()
                out.append({"proc": pid, "user": u, "seq": seq, "t_send": t_send, "t_first": time.time(), "http": -1})
                seq += 1
                await asyncio.sleep(0.01)
                continue
            t_first = time.time()
            row = {"proc": pid, "user": u, "seq": seq, "t_send": t_send, "t_first": t_first, "retried": conn.retried,
                   **parse_response(status, data)}
            if row.get("stage0") == "pending":
                row["t_ready_seen"] = await waiter.wait(row["request_id"])
            out.append(row)
            seq += 1
        conn.close()

    while time.time() < t_start:
        await asyncio.sleep(0.001)
    await asyncio.gather(*(user(u) for u in range(users)))
    waiter.stop = True
    await wt


# ======================================================================== açık döngü
async def open_proc(pid: int, schedule: list[tuple[float, str]], t0: float, payloads: list[bytes], offset: int,
                    out: list, max_conns: int = 400):
    free: list[Conn] = []
    n_open = 0
    n_pay = len(payloads)
    tasks = []

    async def fire(i: int, t_sched: float, phase: str):
        nonlocal n_open
        conn = free.pop() if free else None
        if conn is None:
            n_open += 1
            conn = Conn()
        body = payloads[(offset + i) % n_pay]
        t_send = time.time()
        try:
            status, data = await conn.post("/predict-and-explain", body)
            row = {"proc": pid, "i": i, "phase": phase, "sched_t": t_sched, "sent_t": t_send, "t_send": t_send,
                   "t_first": time.time(), "retried": conn.retried, **parse_response(status, data)}
            free.append(conn)
        except (ConnectionError, asyncio.IncompleteReadError, OSError):
            conn.close()
            n_open -= 1
            row = {"proc": pid, "i": i, "phase": phase, "sched_t": t_sched, "sent_t": t_send, "t_send": t_send,
                   "t_first": time.time(), "http": -1}
        out.append(row)

    for i, (t_rel, phase) in enumerate(schedule):
        t_sched = t0 + t_rel
        d = t_sched - time.time()
        if d > 0:
            await asyncio.sleep(d)
        tasks.append(asyncio.create_task(fire(i, t_sched, phase)))
        if len(tasks) > 2000:
            tasks = [t for t in tasks if not t.done()]
    await asyncio.gather(*tasks)
    for c in free:
        c.close()


def build_schedule(profile: list) -> list[tuple[float, str]]:
    sched, t = [], 0.0
    for name, rate, secs in profile:
        n = int(round(rate * secs))
        sched += [(t + j / rate, name) for j in range(n)] if rate > 0 else []
        t += secs
    return sched


# ======================================================================== süreçler
def _proc_main(kind, pid, args, q):
    try:
        import uvloop
        uvloop.install()
    except ImportError:
        pass
    payloads = load_payloads()
    out: list = []
    if kind == "closed":
        asyncio.run(closed_proc(pid, args["users"], args["t_start"], args["t_end"], payloads, args["prefix"],
                                args["offset"], out))
    else:
        asyncio.run(open_proc(pid, args["schedule"], args["t0"], payloads, args["offset"], out))
    pd.DataFrame(out).to_pickle(args["part"])
    q.put(pid)


def snapshot_loop(stop, rows, interval=0.5):
    import redis
    from app.config import load_config
    cfg = load_config()
    r = redis.Redis.from_url(os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0"))
    keys = ("aof_enabled", "aof_rewrite_in_progress", "aof_rewrite_scheduled", "aof_last_rewrite_time_sec",
            "aof_current_size", "aof_base_size", "latest_fork_usec", "aof_last_bgrewrite_status")
    while not stop.is_set():
        t = time.time()
        try:
            p = r.pipeline(transaction=False)
            p.llen(cfg.queues.urgent_name)
            p.llen(cfg.queues.verify_name)
            p.zcard(cfg.verification.pending_key)
            p.info("persistence")
            p.info("memory")
            p.info("stats")
            u, v, pend, pers, mem, st = p.execute()
            rows.append({"t": t, "urgent_depth": u, "verify_depth": v, "pending_verify": pend,
                         "broker_used_mb": round(mem["used_memory"] / 2**20, 2),
                         "total_forks": st.get("total_forks"), **{k: pers.get(k) for k in keys}})
        except Exception as e:                     # broker geçici olarak yanıt vermezse kaydı atla
            rows.append({"t": t, "error": str(e)[:80]})
        stop.wait(interval)


def fetch_records(rids: list[str], prefix: str) -> pd.DataFrame:
    """Sunucu zaman damgaları: created_at (API), final (acil worker), verification (doğrulama worker'ı)."""
    import redis
    from app.tasks.serialization import unpackb
    r = redis.Redis.from_url(os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0"))
    rows = []
    for i in range(0, len(rids), 2000):
        chunk = rids[i:i + 2000]
        p = r.pipeline(transaction=False)
        for rid in chunk:
            p.hmget(prefix + rid, "request", "final", "verification")
        for rid, (req, fin, ver) in zip(chunk, p.execute()):
            row = {"request_id": rid}
            if req:
                row["created_at"] = unpackb(req).get("created_at")
            if fin:
                f = unpackb(fin)
                row.update({"final_status": f.get("status"), "final_completed_at": f.get("completed_at"),
                            "final_started_at": f.get("started_at"),
                            "urgent_treeshap_ms": (f.get("timings_ms") or {}).get("treeshap"),
                            "urgent_queue_wait_ms": (f.get("timings_ms") or {}).get("queue_wait"),
                            "worker": f.get("worker")})
            if ver:
                v = unpackb(ver)
                row.update({"verification_status": v.get("status"), "verified_at": v.get("completed_at"),
                            "verify_batch_size": v.get("batch_size"),
                            "top1_changed": (v.get("discrepancy") or {}).get("top1_changed")})
            rows.append(row)
    return pd.DataFrame(rows)


def run(kind: str, out_dir: Path, args: dict) -> dict:
    from app.config import load_config
    cfg = load_config()
    prefix = cfg.redis.result_key_prefix
    out_dir.mkdir(parents=True, exist_ok=True)
    procs = int(args.get("procs", 2))
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    t0 = time.time() + 2.0
    import threading
    stop, snaps = threading.Event(), []
    ps = []
    if kind == "closed":
        users, dur = int(args["users"]), float(args["duration"])
        per = [users // procs + (1 if i < users % procs else 0) for i in range(procs)]
        for i in range(procs):
            if per[i] == 0:
                continue
            a = {"users": per[i], "t_start": t0, "t_end": t0 + dur, "prefix": prefix, "offset": i * 5003,
                 "part": out_dir / f"part{i}.pkl"}
            ps.append(ctx.Process(target=_proc_main, args=("closed", i, a, q)))
    else:
        sched = build_schedule(args["profile"])
        for i in range(procs):
            a = {"schedule": sched[i::procs], "t0": t0, "offset": i * 5003, "part": out_dir / f"part{i}.pkl"}
            ps.append(ctx.Process(target=_proc_main, args=("open", i, a, q)))
    for p in ps:                    # önce alt süreçler (fork), SONRA iş parçacığı: iş parçacığı varken fork kilitlenebilir
        p.start()
    th = threading.Thread(target=snapshot_loop, args=(stop, snaps), daemon=True)
    th.start()
    for p in ps:
        p.join()
    t_sent_end = time.time()
    parts = [pd.read_pickle(out_dir / f"part{i}.pkl") for i in range(procs) if (out_dir / f"part{i}.pkl").exists()]
    for i in range(procs):
        (out_dir / f"part{i}.pkl").unlink(missing_ok=True)
    R = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if kind == "open" and len(R):
        R["i"] = R["i"] * procs + R["proc"]                  # genel sıra
    # açık döngüde bekleyenlerin final'i, S3'te doğrulamalar: sistem boşalana kadar bekle (üst sınırlı)
    rids = R["request_id"].dropna().tolist() if "request_id" in R else []
    drain_timeout = float(args.get("drain_timeout", 180))
    verify_timeout = float(args.get("verify_timeout", 0))
    import redis
    r = redis.Redis.from_url(os.environ.get("FASTXAI_BROKER_URL", "redis://redis-broker:6379/0"))
    t_w = time.time()
    while time.time() - t_w < drain_timeout:
        if r.llen(cfg.queues.urgent_name) == 0:
            break
        time.sleep(0.2)
    time.sleep(0.5)
    if verify_timeout > 0:
        t_w = time.time()
        while time.time() - t_w < verify_timeout:
            if r.zcard(cfg.verification.pending_key) == 0 and r.llen(cfg.queues.verify_name) == 0:
                break
            time.sleep(0.5)
        time.sleep(1.0)
    stop.set()
    th.join()
    if rids:
        rec = fetch_records(rids, prefix)
        R = R.merge(rec, on="request_id", how="left")
        for i in range(0, len(rids), 5000):              # broker belleği koşumlar arasında dolmasın (TTL 48 sa)
            r.delete(*[prefix + x for x in rids[i:i + 5000]])
    R.to_csv(out_dir / "requests.csv.gz", index=False, float_format="%.6f")
    pd.DataFrame(snaps).to_csv(out_dir / "snapshots.csv", index=False)
    summ = {"kind": kind, "args": {k: v for k, v in args.items() if k != "profile"}, "profile": args.get("profile"),
            "t0": t0, "t_sent_end": t_sent_end, "t_end": time.time(), "n_requests": int(len(R)),
            "procs": procs, "poll_s": POLL_S, "api": f"{API_HOST}:{API_PORT}"}
    (out_dir / "client.json").write_text(json.dumps(summ, indent=1, default=str))
    return summ


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "payloads":
        make_payloads()
        sys.exit(0)
    kind, out = a[0], Path(a[1])
    opts = {}
    it = iter(a[2:])
    for k in it:
        opts[k.lstrip("-")] = next(it)
    if kind == "closed":
        args = {"users": int(opts["users"]), "duration": float(opts.get("duration", 35)),
                "procs": int(opts.get("procs", 2)), "drain_timeout": float(opts.get("drain_timeout", 180)),
                "verify_timeout": float(opts.get("verify_timeout", 0))}
    else:
        args = {"profile": json.loads(opts["profile"]), "procs": int(opts.get("procs", 2)),
                "drain_timeout": float(opts.get("drain_timeout", 180)),
                "verify_timeout": float(opts.get("verify_timeout", 0))}
    print(json.dumps(run(kind, out, args), default=str))
