"""Adım 21 — Docker'da tekrar ölçüm: HOST yöneticisi (macOS'ta, yerel .venv ile çalışır; K26).

    FASTXAI_CAFFEINATED=1 caffeinate -dimu .venv/bin/python -m benchmark.docker_host run        # bütün plan (~6–8 sa)
    .venv/bin/python -m benchmark.docker_host run pytest offline_eval                            # yalnızca bu işler
    .venv/bin/python -m benchmark.docker_host status                                             # ne bitti, ne kaldı
    .venv/bin/python -m benchmark.docker_host prepare                                            # indeks varyantları

Her iş (benchmark.docker_suite.plan) ayrı ve temiz bir konteynerde çalışır (docker run --rm). Kaldığı yerden devam
eder: geçerli ve başarılı bitmiş iş yeniden koşulmaz (--force ile koşulur).

Ölçüm protokolü (adım 17, host tarafında): Docker VM'nin içinden macOS'taki diğer uygulamalar (Spotify vb.) görünmez,
ama VM ile aynı çekirdekleri paylaşırlar. Bu yüzden "bizim dışımızdaki CPU" HOST'ta ölçülür: sistem CPU'su − VM süreci
(com.apple.Virtualization.VirtualMachine) − Docker Desktop süreçleri. Her işten önce soğuma + boşta kapısı; iş boyunca
1 sn'de bir örnek; ortalama docker.bg_run_max'ı aşarsa ya da örnekler arasında uyku boşluğu varsa iş GEÇERSİZ sayılır
ve bir kez tekrarlanır. Konteynerin içindeki betikler kendi kapılarını da (VM içinden) uygular.
Kayıtlar: results/step21-docker/_kosumlar/<iş>.host.json (+ _host_cpu.csv).
"""
import json
import os
import subprocess
import sys
import threading
import time

import psutil

from app.config import load_config
from benchmark.report_style import REPO_ROOT, git_info

CODE_DIR = REPO_ROOT / "code"
OUT = REPO_ROOT / "results" / "step21-docker"
RUNS = OUT / "_kosumlar"
VOLUME = "fastxai_step21_variants"


class HostCpu:
    """VM ve Docker Desktop dışındaki host CPU'su (sistem yüzdesi, 0–100)."""

    def __init__(self, vm_names):
        self.vm_names = set(vm_names)
        self.ncpu = psutil.cpu_count()
        self.procs: dict[int, psutil.Process] = {}
        psutil.cpu_percent(None)

    def _ours(self):
        for p in psutil.process_iter(["pid", "name", "exe"]):
            try:
                exe = p.info.get("exe") or ""
                if p.info["name"] in self.vm_names or "/Docker.app/" in exe or p.pid == os.getpid():
                    if p.pid not in self.procs:
                        self.procs[p.pid] = p
                        p.cpu_percent(None)
            except (psutil.Error, OSError):
                continue

    def sample(self) -> dict:
        self._ours()
        total = psutil.cpu_percent(None)
        ours = 0.0
        for pid, p in list(self.procs.items()):
            try:
                ours += p.cpu_percent(None)
            except psutil.Error:
                self.procs.pop(pid, None)
        ours_sys = ours / self.ncpu
        return {"t": time.time(), "total": total, "docker": round(ours_sys, 2), "external": round(max(0.0, total - ours_sys), 2)}


def wait_idle(cpu: HostCpu, d) -> dict:
    time.sleep(d.cooldown_seconds)
    t0, ok_since = time.time(), None
    cpu.sample()
    while time.time() - t0 < d.bg_wait_max:
        time.sleep(1.0)
        s = cpu.sample()
        if s["external"] <= d.bg_idle_max:
            ok_since = ok_since or time.time()
            if time.time() - ok_since >= d.bg_idle_seconds:
                return {"waited_s": round(time.time() - t0, 1), "idle": True}
        else:
            ok_since = None
    return {"waited_s": round(time.time() - t0, 1), "idle": False}


def image_id(image: str) -> str:
    r = subprocess.run(["docker", "image", "inspect", "-f", "{{.Id}}", image], capture_output=True, text=True)
    return r.stdout.strip()[:19]


def docker_argv(image: str, args: list[str], cpus=None) -> list[str]:
    commit, dirty = git_info()
    argv = ["docker", "run", "--rm", "--name", "fastxai_step21_bench",
            "-v", f"{REPO_ROOT / 'dataset'}:/work/dataset:ro",
            "-v", f"{CODE_DIR / 'artifacts'}:/host_artifacts:ro",
            "-v", f"{OUT}:/work/results/step21-docker",
            "-v", f"{VOLUME}:/work/code/artifacts_variants",
            "-e", "FASTXAI_RESULTS_DIR=/work/results/step21-docker",
            "-e", f"FASTXAI_CAFFEINATED={os.environ.get('FASTXAI_CAFFEINATED', '')}",
            "-e", f"FASTXAI_GIT_COMMIT={commit or ''}", "-e", f"FASTXAI_GIT_DIRTY={int(bool(dirty))}",
            "-e", f"FASTXAI_IMAGE_ID={image_id(image)}"]
    if cpus:
        argv += ["--cpus", str(cpus)]
    return argv + [image, "python", "-m", "benchmark.docker_suite", *args]


def run_one(item: dict, cfg, cpu: HostCpu) -> dict:
    d = cfg.docker
    RUNS.mkdir(parents=True, exist_ok=True)
    rec_path = RUNS / f"{item['id']}.host.json"
    attempts = []
    for attempt in range(d.max_retries + 1):
        gate = wait_idle(cpu, d)
        samples, stop = [], threading.Event()

        def sampler():
            cpu.sample()
            while not stop.is_set():
                time.sleep(d.host_sample_seconds)
                samples.append(cpu.sample())

        th = threading.Thread(target=sampler, daemon=True)
        th.start()
        t0 = time.time()
        args = ["run", item["job"], item["engine"], item["index"]]
        rc = subprocess.run(docker_argv(d.image, args, item.get("cpus"))).returncode
        stop.set()
        th.join()
        ext = [s["external"] for s in samples] or [0.0]
        gaps = [b["t"] - a["t"] for a, b in zip(samples, samples[1:])] or [0.0]
        valid = (sum(ext) / len(ext) <= d.bg_run_max) and max(gaps) <= d.host_sample_seconds + 2.0
        att = {"attempt": attempt, "start": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0)),
               "seconds": round(time.time() - t0, 1), "returncode": rc, "gate": gate,
               "host_external_cpu_mean": round(sum(ext) / len(ext), 2), "host_external_cpu_max": round(max(ext), 2),
               "host_docker_cpu_mean": round(sum(s["docker"] for s in samples) / max(1, len(samples)), 2),
               "max_sample_gap_s": round(max(gaps), 2), "valid": bool(valid)}
        attempts.append(att)
        with open(RUNS / f"{item['id']}_host_cpu_{attempt}.csv", "w") as f:
            f.write("t,total,docker,external\n")
            for s in samples:
                f.write(f"{s['t']:.2f},{s['total']},{s['docker']},{s['external']}\n")
        print(f"[{item['id']}] deneme {attempt}: rc={rc} {att['seconds']} sn, dış CPU ort. %{att['host_external_cpu_mean']}"
              f" → {'GEÇERLİ' if valid else 'GEÇERSİZ'}", flush=True)
        if valid or rc != 0:
            break
    rec = {"id": item["id"], "plan": item, "attempts": attempts, "final_valid": attempts[-1]["valid"],
           "final_returncode": attempts[-1]["returncode"],
           "protocol": {k: getattr(d, k) for k in ("cooldown_seconds", "bg_idle_max", "bg_idle_seconds", "bg_wait_max",
                                                   "bg_run_max", "max_retries", "host_sample_seconds")}}
    rec_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    return rec


def done(item) -> bool:
    p = RUNS / f"{item['id']}.host.json"
    if not p.exists():
        return False
    r = json.loads(p.read_text())
    # ölçümü tamam, yalnızca betiğin sonundaki rapor adımı hata vermiş iş (gerekçeli not; dönüş kodu kayıtta kalır)
    return r["final_valid"] and (r["final_returncode"] == 0 or bool(r.get("measurement_complete_note")))


def main(argv):
    cfg = load_config()
    from benchmark.docker_suite import plan
    items = plan(cfg)
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        for it in items:
            print(("✓ " if done(it) else "· ") + it["id"])
        return
    if cmd == "prepare":
        sys.exit(subprocess.run(docker_argv(cfg.docker.image, ["prepare"])).returncode)
    if cmd == "run":
        force = "--force" in argv
        only = [a for a in argv[1:] if not a.startswith("--")]
        ids = next((a.split("=", 1)[1].split(",") for a in argv if a.startswith("--ids=")), None)
        todo = [it for it in items if (not only or it["job"] in only) and (not ids or it["id"] in ids)
                and (force or not done(it))]
        print(f"{len(todo)} iş koşulacak (planda {len(items)})", flush=True)
        cpu = HostCpu(cfg.docker.vm_process_names)
        prep = subprocess.run(docker_argv(cfg.docker.image, ["prepare"])).returncode
        if prep != 0:
            sys.exit("prepare başarısız")
        for it in todo:
            run_one(it, cfg, cpu)
        return
    if cmd == "note":                                   # note <iş_id> <gerekçe>: ölçüm tamam, hata rapor adımında
        f = RUNS / f"{argv[1]}.host.json"
        r = json.loads(f.read_text())
        r["measurement_complete_note"] = " ".join(argv[2:])
        f.write_text(json.dumps(r, indent=2, ensure_ascii=False))
        return
    sys.exit("kullanım: python -m benchmark.docker_host status|prepare|run [iş ...] [--force]|note <iş> <gerekçe>")


if __name__ == "__main__":
    main(sys.argv[1:])
