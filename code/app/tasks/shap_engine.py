"""Adım 6 — TreeSHAP açıklama motoru (ground truth üreticisi).

Sistemin "pahalı" bileşeni budur; Fast-XAI'nin bütün amacı, bu motorun çağrılmasını kullanıcının
bekleme süresinden ayırmaktır. Hit yolunda bu motor ASLA çağrılmaz (spec §0, K8).

Arka uçlar (config.shap.backend):
- "xgboost_native": Booster.predict(pred_contribs=True) — XGBoost'un C++ TreeSHAP'ı. Referans.
  En hızlı gerçekleştirim olduğu için baseline'ı yapay biçimde yavaşlatmaz (spec §9 ruhu).
- "shap": shap.TreeExplainer — bağımsız çapraz doğrulama; değerler birebir aynıdır.

Tüm SHAP değerleri log-odds ölçeğindedir:  base_value + Σ shap_i = logit(p)  (yerel doğruluk).
"""
import json
import logging
import time

import numpy as np
import pandas as pd
import xgboost as xgb

from app.config import Config, load_config
from app.models.xgboost_model import XGBModel

log = logging.getLogger(__name__)


class ShapEngine:
    def __init__(self, model: XGBModel, backend: str = "xgboost_native", nthread: int = 1):
        self.model = model
        self.backend = backend
        self.nthread = nthread
        self.feature_names = model.feature_names
        self._booster = model.model.get_booster()
        self._booster.set_param({"nthread": nthread})
        if backend == "xgboost_native":
            self._explainer = None
        elif backend == "shap":
            import shap
            self._explainer = shap.TreeExplainer(model.model)
        else:
            raise ValueError(f"Bilinmeyen SHAP backend: {backend}")
        self.base_value = self._compute_base_value()

    @classmethod
    def from_config(cls, model: XGBModel, config: Config) -> "ShapEngine":
        return cls(model, config.shap.backend, config.shap.nthread)

    @property
    def model_version(self) -> str | None:
        return self.model.version

    def _to_matrix(self, X) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            if list(X.columns) != self.feature_names:
                raise ValueError("Girdi sütunları modelin sütunlarıyla aynı sırada değil")
            X = X.to_numpy()
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 1:
            X = X[None, :]
        if X.shape[1] != len(self.feature_names):
            raise ValueError(f"Beklenen {len(self.feature_names)} sütun, gelen {X.shape[1]}")
        return X

    def _native_contribs(self, X: np.ndarray) -> np.ndarray:
        dm = xgb.DMatrix(X, feature_names=self.feature_names, nthread=self.nthread)
        return self._booster.predict(dm, pred_contribs=True)   # son sütun = bias (base_value)

    def _compute_base_value(self) -> float:
        probe = np.full((1, len(self.feature_names)), np.nan, dtype=np.float32)
        return float(self._native_contribs(probe)[0, -1])

    def explain(self, X) -> np.ndarray:
        """(n, d) float32 SHAP matrisi — log-odds ölçeğinde, bias sütunu hariç.

        Toplu çağrı tekil çağrılardan verimlidir; doğrulama hattı bunu kullanır (spec §4.1).
        """
        X = self._to_matrix(X)
        if self.backend == "xgboost_native":
            values = self._native_contribs(X)[:, :-1]
        else:
            values = self._explainer.shap_values(X)
        return np.asarray(values, dtype=np.float32)

    def explain_one(self, x) -> np.ndarray:
        """Tek başvuru için (d,) SHAP vektörü."""
        return self.explain(x)[0]

    def margin(self, X) -> np.ndarray:
        """Modelin ham çıktısı (log-odds) — yerel doğruluk denetimi için."""
        dm = xgb.DMatrix(self._to_matrix(X), feature_names=self.feature_names, nthread=self.nthread)
        return self._booster.predict(dm, output_margin=True)

    def local_accuracy_error(self, X) -> float:
        """max |base + Σ shap − logit(p)|. ~1e-5 düzeyinde olmalı (float32 yuvarlaması)."""
        shap_values = self.explain(X)
        return float(np.abs(self.base_value + shap_values.sum(axis=1, dtype=np.float64)
                            - self.margin(X)).max())


def top1_margin_ratio(shap_values: np.ndarray) -> np.ndarray:
    """Açıklama marjı (K12): |2. en büyük katkı| / |1. en büyük katkı| ∈ [0, 1].

    0'a yakın → ilk neden açık ara önde (kararlı); 1'e yakın → ilk iki neden neredeyse eşit
    (top-1 kırılgan). Sıfır vektör → 1 (kırılgan sayılır). (n, d) veya (d,) girdi.
    """
    s = np.sort(np.abs(np.atleast_2d(shap_values)), axis=1)
    return np.divide(s[:, -2], s[:, -1], out=np.ones(len(s)), where=s[:, -1] > 0)


def top_k(shap_vector: np.ndarray, feature_names: list[str], k: int = 3) -> list[dict]:
    """|katkı|'ya göre en belirleyici k neden — kullanıcıya gösterilecek biçim (spec §4)."""
    order = np.argsort(-np.abs(shap_vector))[:k]
    return [{"feature": feature_names[i], "contribution": round(float(shap_vector[i]), 4)}
            for i in order]


def top_reasons(shap_vector: np.ndarray, x_model: np.ndarray, feature_names: list[str], k: int) -> list[dict]:
    """API yanıtındaki top_reasons: katkı açıklamadan, `value` başvurunun KENDİ değeri (K16).

    API (ön açıklama, senkron yol) ve Celery worker'ı (acil kuyruk) aynı fonksiyonu kullanır.
    """
    reasons = top_k(shap_vector, feature_names, k=k)
    for r in reasons:
        v = x_model[feature_names.index(r["feature"])]
        r["value"] = None if np.isnan(v) else round(float(v), 6)
    return reasons


# --------------------------------------------------------------------------- ölçüm
def _bench_single(fn, X: np.ndarray, reps: int) -> dict:
    wall, cpu = [], []
    for i in range(reps):
        row = X[i:i + 1]
        t, c = time.perf_counter(), time.process_time()
        fn(row)
        wall.append(time.perf_counter() - t)
        cpu.append(time.process_time() - c)
    p50, p95, p99 = np.percentile(np.array(wall) * 1e3, [50, 95, 99])
    return {"wall_ms": {"p50": round(p50, 3), "p95": round(p95, 3), "p99": round(p99, 3)},
            "cpu_ms_mean": round(float(np.mean(cpu)) * 1e3, 3)}


def _bench_batch(engine: ShapEngine, X: np.ndarray, n: int) -> dict:
    t, c = time.perf_counter(), time.process_time()
    engine.explain(X[:n])
    wall, cpu = time.perf_counter() - t, time.process_time() - c
    return {"n": n, "wall_ms_per_row": round(wall / n * 1e3, 4),
            "cpu_ms_per_row": round(cpu / n * 1e3, 4)}


def run_benchmark(model: XGBModel, X_test: pd.DataFrame, config: Config) -> dict:
    sc = config.shap
    X = X_test.to_numpy(dtype=np.float32)
    booster = model.model.get_booster()
    engine = ShapEngine(model, "xgboost_native", nthread=1)

    report = {
        "model_version": model.version,
        "n_features": len(engine.feature_names),
        "base_value_logodds": round(engine.base_value, 6),
        "base_value_probability": round(float(1 / (1 + np.exp(-engine.base_value))), 6),
        "predict_single": _bench_single(lambda r: booster.inplace_predict(r), X, sc.benchmark_single_reps),
        "shap_single": {},
        "shap_batch": {},
    }
    for backend in ("xgboost_native", "shap"):
        e = ShapEngine(model, backend, nthread=1)
        report["shap_single"][backend] = _bench_single(e.explain, X, sc.benchmark_single_reps)

    for nt in (1, 8):
        e = ShapEngine(model, "xgboost_native", nthread=nt)
        report["shap_batch"][f"nthread_{nt}"] = [_bench_batch(e, X, n) for n in sc.benchmark_batch_sizes]

    single_cpu = report["shap_single"]["xgboost_native"]["cpu_ms_mean"]
    predict_cpu = report["predict_single"]["cpu_ms_mean"]
    largest = report["shap_batch"]["nthread_1"][-1]
    report["ratios"] = {
        "shap_vs_predict_cpu": round(single_cpu / predict_cpu, 1),
        "batch_speedup_cpu_nthread1": round(single_cpu / largest["cpu_ms_per_row"], 2),
        "shap_lib_overhead_single_wall": round(
            report["shap_single"]["shap"]["wall_ms"]["p50"]
            / report["shap_single"]["xgboost_native"]["wall_ms"]["p50"], 2),
    }

    sample = X[:2000]
    native = ShapEngine(model, "xgboost_native").explain(sample)
    lib = ShapEngine(model, "shap").explain(sample)
    report["validation"] = {
        "backends_max_abs_diff": float(np.abs(native - lib).max()),
        "local_accuracy_max_err": engine.local_accuracy_error(sample),
        "n_rows_checked": len(sample),
    }

    mean_abs = np.abs(ShapEngine(model, "xgboost_native", nthread=8).explain(X)).mean(axis=0)
    order = np.argsort(-mean_abs)[:15]
    report["top15_mean_abs_shap_test"] = {engine.feature_names[i]: round(float(mean_abs[i]), 4)
                                         for i in order}
    report["n_features_nonzero_mean_abs_shap"] = int((mean_abs > 0).sum())
    return report


if __name__ == "__main__":
    from app.models.xgboost_model import model_dir
    from app.pipeline.preprocessing import build_model_matrices

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    matrices, _, _ = build_model_matrices(config)
    model = XGBModel.load(model_dir(config))

    report = run_benchmark(model, matrices["test"][1], config)
    r = report
    log.info("Tahmin (tek)     : p50 %.3f ms, CPU %.3f ms",
             r["predict_single"]["wall_ms"]["p50"], r["predict_single"]["cpu_ms_mean"])
    for backend, v in r["shap_single"].items():
        log.info("SHAP tek (%-14s): p50 %.3f ms, p99 %.3f ms, CPU %.3f ms",
                 backend, v["wall_ms"]["p50"], v["wall_ms"]["p99"], v["cpu_ms_mean"])
    for key, rows in r["shap_batch"].items():
        for row in rows:
            log.info("SHAP toplu %s n=%5d: %.4f ms/satır (duvar), %.4f ms/satır (CPU)",
                     key, row["n"], row["wall_ms_per_row"], row["cpu_ms_per_row"])
    log.info("Oranlar: %s", r["ratios"])
    log.info("Doğrulama: %s", r["validation"])

    out = config.path("artifacts_dir") / "reports" / "step6_shap_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Rapor yazıldı: %s", out)
