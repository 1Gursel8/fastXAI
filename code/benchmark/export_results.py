"""Önceki adımların kayıtlı ölçüm çıktılarını results/<adım>/data/ altına aktarır (adım 16 sonrası, kullanıcı isteği).

Ölçüm YAPMAZ: artifacts/reports/ altındaki dosyalar (git'e girmez) kopyalanır; 5 MB'tan büyük CSV'ler
gzip ile sıkıştırılır. Her klasöre, hangi dosyanın nereden ve ne zaman geldiğini yazan bir
`provenance.json` konur. Görseller ardından: python -m benchmark.generate_reports step13 step15

  .venv/bin/python -m benchmark.export_results step13 step15
"""
import gzip
import hashlib
import json
import shutil
import sys
import time

from app.config import load_config
from benchmark.report_style import step_dirs

EXPORTS = {
    "step13": ("step13_cevrimdisi_dogruluk", {
        "results_offline_test.csv": "step13_results_offline_test.csv",
        "step13_offline_eval.json": "step13_offline_eval.json",
        "step13_offline_eval_centroid_pool.json": "step13_offline_eval_centroid_pool.json",
        "gate_selection.json": "step13_gate_selection_val.json",
        "gate_single_vs_dual.json": "step13_gate_single_vs_dual.json",
    }),
    "step15": ("step15_asenkron_mimari", {
        "step15_async_report_4w.json": "step15_async_report_4w.json",
        "step15_async_report_1w.json": "step15_async_report_1w.json",
        "step15_latency_breakdown.json": "step15_latency_breakdown.json",
        "step15_warm_up.json": "step15_warm_up.json",
    }),
}
GZIP_OVER_BYTES = 5 * 2 ** 20


def export(step: str) -> list:
    cfg = load_config()
    src_dir = cfg.path("artifacts_dir") / "reports"
    slug, files = EXPORTS[step]
    d = step_dirs(slug)["data"]
    prov_path = d / "provenance.json"
    prov = json.loads(prov_path.read_text()) if prov_path.exists() else {}
    out = []
    for src_name, dst_name in files.items():
        src = src_dir / src_name
        if not src.exists():
            raise SystemExit(f"kaynak yok: {src} (ilgili adımın betiği çalıştırılmalı)")
        if src.suffix == ".csv" and src.stat().st_size > GZIP_OVER_BYTES:
            dst = d / (dst_name + ".gz")
            with open(src, "rb") as f_in, gzip.open(dst, "wb", compresslevel=9) as f_out:
                shutil.copyfileobj(f_in, f_out)
        else:
            dst = d / dst_name
            shutil.copyfile(src, dst)
        prov[dst.name] = {"source": f"code/artifacts/reports/{src_name}",
                          "source_modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(src.stat().st_mtime)),
                          "sha256_source": hashlib.sha256(src.read_bytes()).hexdigest()[:16],
                          "exported": time.strftime("%Y-%m-%d %H:%M")}
        out.append(dst)
    prov_path.write_text(json.dumps(prov, indent=2, ensure_ascii=False))
    return out


if __name__ == "__main__":
    for s in sys.argv[1:] or list(EXPORTS):
        for p in export(s):
            print(p)
