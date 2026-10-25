"""Adım 21 — Docker Compose yığınının uçtan uca doğrulaması (bitti ölçütü: "docker compose up ile tüm sistem ayağa
kalkıyor"; K26).

    .venv/bin/python -m benchmark.compose_check host        # host'ta: yığını açar, istemciyi çalıştırır, kapatır

Ölçüm konteyneri düzeninin (docker_suite) aksine burada sistem GERÇEK dağıtım düzenindedir: iki Redis, API, 4 acil +
1 doğrulama worker'ı, sevkiyat worker'ı ve Beat ayrı konteynerlerde; istemci de ayrı bir konteynerde (bench) ve API'ye
Compose ağı üzerinden HTTP ile bağlanır. Ölçülenler:
  1. /health (motor, indeks, kapılar, kuyruklar)
  2. yüksüz: her istek sırayla; bekleyen (pending) istekte GET ile final'e kadar yoklanır → ilk yanıt ve açıklamanın
     hazır olması
  3. patlama: istekler arka arkaya; sonra hepsi final olana kadar yoklanır → kuyruk birikmesi
  4. iki aşamalı model: ön açıklama alanlarda Beat'in sevkiyatıyla doğrulamanın gelmesi (verification_status)
  5. parite: karar, ön açıklama sunulup sunulmadığı ve olasılık, çevrimdışı değerlendirmeyle (adım 13 CSV) aynı mı?
Konteyner bellekleri (docker stats) ve host'ta VM dışındaki CPU (adım 17 protokolü) kaydedilir.
Çıktı: results/step21-docker/compose/{data,figures,tables}
"""
import json
import math
import os
import subprocess
import sys
import threading
import time

import numpy as np
import pandas as pd

from app.config import load_config

SLUG = "compose"


def pct(v) -> dict:
    a = np.asarray(v, dtype=float)
    if not len(a):
        return {"n": 0}
    p50, p95, p99 = np.percentile(a, [50, 95, 99])
    return {"n": int(len(a)), "p50": round(float(p50), 3), "p95": round(float(p95), 3), "p99": round(float(p99), 3),
            "max": round(float(a.max()), 3)}


# --------------------------------------------------------------------------- istemci (bench konteynerinde)
def test_payloads(config, n: int) -> list:
    """Test kümesinin ilk n başvurusu (bölme sırasıyla), CSV parça parça okunarak (4 GB'lık VM'de bütün veri
    belleğe alınmaz)."""
    from app.pipeline.splitting import load_splits
    ids = load_splits(config)["test"].iloc[:n]
    order = {int(v): i for i, v in enumerate(ids)}
    rows = []
    for chunk in pd.read_csv(config.path("dataset"), chunksize=50_000):
        rows.append(chunk[chunk["SK_ID_CURR"].isin(order)])
    raw = pd.concat(rows)
    raw = raw.assign(_o=raw["SK_ID_CURR"].map(order)).sort_values("_o")
    out = []
    for _, row in raw.iterrows():
        f = {k: (None if isinstance(v, float) and math.isnan(v) else (v.item() if hasattr(v, "item") else v))
             for k, v in row.drop(["SK_ID_CURR", "TARGET", "_o"]).items()}
        out.append((int(row["SK_ID_CURR"]), f))
    return out


def client() -> dict:
    import httpx
    config = load_config()
    c = config.docker.compose_check
    base = os.environ.get("FASTXAI_API_URL", "http://api:8000")
    http = httpx.Client(base_url=base, timeout=30.0)
    health0 = http.get("/health").json()
    payloads = test_payloads(config, c.n_paced + c.n_burst)
    paced, burst = payloads[:c.n_paced], payloads[c.n_paced:]
    rows = []

    def post(sk, f, phase):
        t0 = time.perf_counter()
        r = http.post("/predict-and-explain", json={"features": f, "application_id": str(sk)})
        t1 = time.perf_counter()
        j = r.json()
        e = j.get("explanation") or {}           # POST yanıtında aşama alanları "explanation" içinde (GET'te üst düzeyde)
        return {"phase": phase, "SK_ID_CURR": sk, "http": r.status_code, "t_sent": t0, "first_ms": (t1 - t0) * 1e3,
                "request_id": j.get("request_id"), "stage0": e.get("stage"), "decision": j.get("decision"),
                "probability": j.get("probability"), "verification_status0": e.get("verification_status")}

    def poll_until(recs, cond, timeout):
        pending = {r["request_id"]: r for r in recs}
        deadline = time.time() + timeout
        while pending and time.time() < deadline:
            for rid, r in list(pending.items()):
                j = http.get(f"/explanation/{rid}").json()
                ok, key = cond(j)
                if ok:
                    r[key] = (time.perf_counter() - r["t_sent"]) * 1e3          # istemcide (yoklama aralığı dahil)
                    r[key.replace("_ms", "_stage")] = j.get("stage")
                    for srv in ("completed_in_ms", "verified_in_ms"):         # sunucunun kendi ölçtüğü süre
                        if j.get(srv) is not None:
                            r[f"server_{srv}"] = j[srv]
                    del pending[rid]
            if pending:
                time.sleep(c.poll_seconds)
        return len(pending)

    final_cond = lambda j: (j.get("stage") in ("final", "failed"), "ready_ms")                      # noqa: E731
    ver_cond = lambda j: (j.get("verification_status") in ("verified", "failed", "not_sampled"), "verified_ms")  # noqa: E731
    # 2 — yüksüz: her pending istek bitmeden sonrakine geçilmez
    for sk, f in paced:
        r = post(sk, f, "yuksuz")
        if r["stage0"] == "pending":
            poll_until([r], final_cond, c.final_timeout_seconds)
        rows.append(r)
    # 3 — patlama
    t_burst = time.perf_counter()
    brows = [post(sk, f, "patlama") for sk, f in burst]
    send_s = time.perf_counter() - t_burst
    left_final = poll_until([r for r in brows if r["stage0"] == "pending"], final_cond, c.final_timeout_seconds)
    rows += brows
    # 4 — doğrulama (ön açıklama alanlar; Beat sevkiyatı)
    prelim = [r for r in rows if r["stage0"] == "preliminary"]
    left_ver = poll_until(prelim, ver_cond, c.verify_timeout_seconds)
    health1 = http.get("/health").json()
    df = pd.DataFrame(rows)
    for col in ("ready_ms", "verified_ms", "server_completed_in_ms", "server_verified_in_ms"):
        if col not in df:
            df[col] = np.nan
    df["t_sent"] = df["t_sent"] - df["t_sent"].min()
    # 5 — parite (adım 20 indeksi; çevrimdışı CSV konteynerdeki artifacts kopyasından)
    off = pd.read_csv(config.path("artifacts_dir") / "reports" / "results_offline_test.csv",
                      float_precision="round_trip").set_index("SK_ID_CURR")
    o = off.loc[df["SK_ID_CURR"]]
    parity = {"n": int(len(df)),
              "decision_equal": int((df["decision"].to_numpy() == o["decision"].to_numpy()).sum()),
              "served_equal": int(((df["stage0"] == "preliminary").to_numpy() == o["is_served"].to_numpy()).sum()),
              "probability_equal_6dp": int((df["probability"].to_numpy() == np.round(o["probability"].to_numpy(), 6)).sum()),
              "probability_max_abs_diff": float(np.abs(df["probability"].to_numpy() - o["probability"].to_numpy()).max())}
    summ = {
        "health_before": health0, "health_after": health1, "n_paced": len(paced), "n_burst": len(burst),
        "burst_send_seconds": round(send_s, 2), "burst_send_rate_per_s": round(len(burst) / send_s, 1),
        "left_without_final": left_final, "left_without_verification": left_ver,
        "first_response_ms": {ph: {st: pct(g["first_ms"]) for st, g in df[df.phase == ph].groupby("stage0")}
                              for ph in ("yuksuz", "patlama")},
        "ready_ms_pending": {ph: pct(df[(df.phase == ph) & (df.stage0 == "pending")]["ready_ms"].dropna())
                             for ph in ("yuksuz", "patlama")},
        "verification_ms": pct(df[df.stage0 == "preliminary"]["verified_ms"].dropna()),
        "server_completed_in_ms": {ph: pct(df[(df.phase == ph) & (df.stage0 == "pending")]["server_completed_in_ms"].dropna())
                                   for ph in ("yuksuz", "patlama")},
        "server_verified_in_ms": pct(df["server_verified_in_ms"].dropna()),
        "stage0_counts": df["stage0"].value_counts(dropna=False).to_dict(),
        "served_rate": round(float((df.stage0 == "preliminary").mean()), 4), "http_errors": int((df.http != 200).sum()),
        "parity_with_offline": parity, "api_url": base, "poll_seconds": c.poll_seconds,
    }
    from benchmark.report_style import step_dirs
    d = step_dirs(SLUG)["data"]
    df.to_csv(d / "step21_compose_requests.csv", index=False)
    (d / "step21_compose_client.json").write_text(json.dumps(summ, indent=2, ensure_ascii=False, default=str))
    return summ


# --------------------------------------------------------------------------- host
def host() -> dict:
    from benchmark.docker_host import OUT, HostCpu, wait_idle
    from benchmark.report_style import git_info
    config = load_config()
    d = config.docker
    code = config.path("artifacts_dir").parent
    dc = ["docker", "compose", "-f", str(code / "docker-compose.yml")]
    data = OUT / SLUG / "data"
    data.mkdir(parents=True, exist_ok=True)
    cpu = HostCpu(d.vm_process_names)
    gate = wait_idle(cpu, d)
    t0 = time.time()
    up = subprocess.run(dc + ["up", "-d", "--wait"], capture_output=True, text=True)
    up_s = round(time.time() - t0, 1)
    ps = subprocess.run(dc + ["ps", "--format", "json"], capture_output=True, text=True).stdout
    samples, stop = [], threading.Event()

    def sampler():
        cpu.sample()
        while not stop.is_set():
            time.sleep(d.host_sample_seconds)
            samples.append(cpu.sample())

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    commit, dirty = git_info()
    run = subprocess.run(dc + ["--profile", "bench", "run", "--rm", "-e", "FASTXAI_API_URL=http://api:8000",
                               "-e", f"FASTXAI_GIT_COMMIT={commit or ''}", "-e", f"FASTXAI_GIT_DIRTY={int(bool(dirty))}",
                               "bench", "python", "-m", "benchmark.compose_check", "client"])
    stats = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{json .}}"], capture_output=True, text=True).stdout
    stop.set()
    th.join()
    logs = subprocess.run(dc + ["logs", "--no-color", "--tail", "200"], capture_output=True, text=True).stdout
    down = subprocess.run(dc + ["down"], capture_output=True, text=True).returncode
    ext = [s["external"] for s in samples] or [0.0]
    rec = {"compose_up_returncode": up.returncode, "compose_up_seconds": up_s, "compose_up_stderr_tail": up.stderr[-2000:],
           "services": [json.loads(line) for line in ps.splitlines() if line.strip().startswith("{")],
           "client_returncode": run.returncode, "docker_stats": [json.loads(x) for x in stats.splitlines() if x.strip()],
           "compose_down_returncode": down, "gate": gate,
           "host_external_cpu_mean": round(sum(ext) / len(ext), 2), "host_external_cpu_max": round(max(ext), 2),
           "valid": sum(ext) / len(ext) <= d.bg_run_max, "git_commit": commit, "git_uncommitted_changes": dirty,
           "date": time.strftime("%Y-%m-%d %H:%M")}
    (data / "step21_compose_host.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    (data / "step21_compose_logs_tail.txt").write_text(logs)
    return rec


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "host"
    if cmd == "client":
        s = client()
        print(json.dumps({k: s[k] for k in ("served_rate", "http_errors", "left_without_final", "left_without_verification",
                                            "parity_with_offline")}, indent=1, ensure_ascii=False))
    else:
        r = host()
        print(json.dumps({k: r[k] for k in ("compose_up_returncode", "compose_up_seconds", "client_returncode",
                                            "host_external_cpu_mean", "valid")}, indent=1))
