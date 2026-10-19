"""Adım 14 — Tek bir başvurunun uçtan uca işlenmesi (servis katmanı, HTTP'den bağımsız).

Akış (spec §4, §8.7 FAZ 1 davranışı):
  ham alanlar → deterministik temizlik (adım 1) → one-hot (adım 3) → XGBoost kararı
  → X_index (adım 8) → DualTreeRouter (adım 11, K15 kapısı)
    • served → ön açıklama (centroid_shap), stage "preliminary", source "cache"  — TreeSHAP YOK
    • miss / kapıdan geçmedi → ADIM 14'te SENKRON TreeSHAP, stage "final", source "computed"
      (adım 15'te bu yol Celery acil kuyruğuna taşınacak; yanıt "pending" olacak)

Sonuçlar şimdilik süreç belleğindeki bir ResultStore'da tutulur (adım 15'te Redis).
"""
import logging
import threading
import time
import uuid
from collections import OrderedDict, deque

import numpy as np
import pandas as pd

from app.config import Config, load_config

log = logging.getLogger(__name__)


class InputError(ValueError):
    """İstemci hatası (HTTP 422)."""


class ResultStore:
    """Sınırlı boyutlu, iş parçacığı güvenli bellek içi sonuç deposu (adım 15'te Redis'e geçer)."""

    def __init__(self, max_items: int):
        self.max_items = max_items
        self._data: OrderedDict[str, dict] = OrderedDict()
        self._lock = threading.Lock()

    def put(self, request_id: str, record: dict) -> None:
        with self._lock:
            self._data[request_id] = record
            self._data.move_to_end(request_id)
            while len(self._data) > self.max_items:
                self._data.popitem(last=False)

    def get(self, request_id: str) -> dict | None:
        with self._lock:
            return self._data.get(request_id)


class RollingStats:
    """Son window_seconds içindeki istekler için hit / served oranı (/health)."""

    def __init__(self, window_seconds: float):
        self.window = window_seconds
        self._events: deque = deque()
        self._lock = threading.Lock()
        self.total = 0

    def record(self, is_hit: bool, is_served: bool) -> None:
        now = time.time()
        with self._lock:
            self._events.append((now, is_hit, is_served))
            self.total += 1
            self._trim(now)

    def _trim(self, now: float) -> None:
        while self._events and self._events[0][0] < now - self.window:
            self._events.popleft()

    def snapshot(self) -> dict:
        with self._lock:
            self._trim(time.time())
            n = len(self._events)
            hits = sum(e[1] for e in self._events)
            served = sum(e[2] for e in self._events)
        return {"requests_window": n, "hit_rate": round(hits / n, 4) if n else None,
                "served_rate": round(served / n, 4) if n else None, "requests_total": self.total}


class ExplainService:
    def __init__(self, config: Config):
        from app.core.router import load_router
        from app.models.decision import load_threshold
        from app.models.xgboost_model import XGBModel, model_dir
        from app.pipeline.data_loading import ANOMALY_FLAG_COLUMN
        from app.pipeline.normalization import load_scaler
        from app.pipeline.preprocessing import Preprocessor, preprocessor_path
        from app.tasks.shap_engine import ShapEngine

        t0 = time.perf_counter()
        self.config = config
        self.model = XGBModel.load(model_dir(config))
        self.model_version = self.model.version
        self.booster = self.model.model.get_booster()
        self.threshold = load_threshold(config, self.model_version)
        self.pre = Preprocessor.load(preprocessor_path(config))
        self.scaler = load_scaler(config, self.model_version)
        self.router = load_router(config, self.model_version)
        self.engine = ShapEngine.from_config(self.model, config)
        self.feature_names = self.model.feature_names
        # Ham girdi alanları = önişleme girdisi − adım 1'de türetilen bayrak
        self.raw_columns = [c for c in self.pre.numeric_columns if c != ANOMALY_FLAG_COLUMN] + list(self.pre.categories)
        self.yes_no = set(config.preprocessing.yes_no_columns)
        from app.api.fast_path import FastRowTransformer
        self.fast = FastRowTransformer(config, self.pre, self.scaler) if config.api.fast_path else None
        self.store = ResultStore(config.api.result_store_max_items)
        self.stats = RollingStats(config.api.health_window_seconds)
        self.started_at = time.time()
        self.load_seconds = round(time.perf_counter() - t0, 2)
        log.info("ExplainService hazır: model %s, %d centroid, %.2f s", self.model_version,
                 sum(len(t.centroids) for t in self.router.index.values()), self.load_seconds)

    # ------------------------------------------------------------------ girdi
    def _validate(self, features: dict) -> None:
        unknown = sorted(set(features) - set(self.raw_columns))
        missing = sorted(set(self.raw_columns) - set(features))
        if unknown:
            raise InputError(f"Bilinmeyen alanlar: {unknown[:10]}{' …' if len(unknown) > 10 else ''}")
        if missing:
            raise InputError(f"Eksik alanlar ({len(missing)}): {missing[:10]}{' …' if len(missing) > 10 else ''}"
                             " — değeri bilinmeyen alanlar null olarak gönderilmeli")
        for c in self.yes_no:
            if features[c] not in ("Y", "N"):
                raise InputError(f"{c} 'Y' ya da 'N' olmalı, gelen: {features[c]!r}")
        for c in self.raw_columns:
            if c in self.pre.categories or c in self.yes_no or features[c] is None:
                continue
            try:
                float(features[c])
            except (TypeError, ValueError):
                raise InputError(f"{c} sayısal olmalı, gelen: {features[c]!r}")

    def _to_frame(self, features: dict) -> pd.DataFrame:
        row = {}
        for c in self.raw_columns:
            v = features[c]
            if c in self.pre.categories or c in self.yes_no:
                row[c] = None if v is None else str(v)
            else:
                row[c] = np.nan if v is None else float(v)
        return pd.DataFrame([row])

    def transform_row(self, features: dict):
        """Döner: (x_model (1, n) float32, x_index (d,) float32, görülmemiş kategoriler)."""
        from app.pipeline.data_loading import clean_deterministic
        if self.fast is not None:
            x, x_index, unseen = self.fast.transform(features)
            return x[None, :], x_index, unseen
        cleaned = clean_deterministic(self._to_frame(features), self.config)
        X_model = self.pre.transform(cleaned)
        return X_model.to_numpy(np.float32), self.scaler.transform(X_model)[0], self.pre.unseen_category_counts(cleaned)

    # ------------------------------------------------------------------ ana akış
    def predict_and_explain(self, features: dict, application_id: str | None = None,
                            force_treeshap: bool = False) -> dict:
        """force_treeshap=True: önbelleği atlayıp her zaman TreeSHAP hesaplar — YALNIZCA ölçüm içindir
        (önbelleksiz baseline ile karşılaştırma, benchmark/api_examples.py). API bu seçeneği açmaz."""
        from app.models.decision import ACCEPTED, REJECTED

        t = {}
        t0 = time.perf_counter()
        self._validate(features)
        x, x_index, unseen = self.transform_row(features)
        t["preprocess"] = time.perf_counter() - t0

        t1 = time.perf_counter()
        p = float(self.booster.inplace_predict(x)[0])            # hızlı yol (adım 4/6 bulgusu)
        decision = REJECTED if p >= self.threshold else ACCEPTED
        t["predict"] = time.perf_counter() - t1

        t2 = time.perf_counter()
        res = self.router.query(decision, x_index)
        t["cache"] = time.perf_counter() - t2

        request_id = str(uuid.uuid4())
        explanation = {"tree_kind": res.tree_kind, "centroid_id": res.centroid_id if res.is_hit else None,
                       "centroid_margin": None if res.centroid_margin is None else round(res.centroid_margin, 4)}
        if res.is_served and not force_treeshap:
            shap_vec, stage, source, verified = res.shap, "preliminary", "cache", False
            explanation["served_reason"] = "hit_and_margin_gate"
        else:
            t3 = time.perf_counter()
            shap_vec = self.engine.explain(x)[0]                  # ADIM 14: senkron (adım 15'te kuyruk)
            t["treeshap"] = time.perf_counter() - t3
            stage, source, verified = "final", "computed", True
            explanation["served_reason"] = ("forced_baseline" if force_treeshap else
                                            "miss" if not res.is_hit else "gated_by_margin")
        explanation.update({"stage": stage, "source": source, "is_verified": verified,
                            "top_reasons": self.top_reasons(shap_vec, x[0])})
        t["total"] = time.perf_counter() - t0
        self.stats.record(res.is_hit, res.is_served)

        response = {
            "request_id": request_id, "application_id": application_id,
            "decision": decision, "probability": round(p, 6), "model_version": self.model_version,
            "explanation": explanation,
            "warnings": {"unseen_categories": unseen} if unseen else {},
            "timings_ms": {k: round(v * 1e3, 3) for k, v in t.items()},
        }
        self.store.put(request_id, {**response, "shap": shap_vec.astype(float).round(6).tolist(),
                                    "created_at": time.time()})
        return response

    def top_reasons(self, shap_vec: np.ndarray, x_model: np.ndarray) -> list[dict]:
        from app.tasks.shap_engine import top_k
        reasons = top_k(shap_vec, self.feature_names, k=self.config.api.top_k)
        for r in reasons:                                         # değer başvurunun KENDİ değeri
            v = x_model[self.feature_names.index(r["feature"])]
            r["value"] = None if np.isnan(v) else round(float(v), 6)
        return reasons

    def get_explanation(self, request_id: str) -> dict | None:
        rec = self.store.get(request_id)
        if rec is None:
            return None
        e = rec["explanation"]
        return {"request_id": request_id, "decision": rec["decision"], "stage": e["stage"],
                "source": e["source"], "is_verified": e["is_verified"], "was_updated": False,
                "discrepancy": None, "top_reasons": e["top_reasons"]}   # doğrulama adım 16'da

    def health(self) -> dict:
        import psutil
        proc = psutil.Process()
        return {
            "status": "ok", "model_version": self.model_version,
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_mb": round(proc.memory_info().rss / 1e6, 1),
            "tree_size": {k: int(len(t.centroids)) for k, t in self.router.index.items()},
            "margin_gate": {k: self.router.gate_for(k) for k in self.router.index},
            "uptime_seconds": round(time.time() - self.started_at, 1),
            "load_seconds": self.load_seconds,
            **self.stats.snapshot(),
        }


def build_service(config: Config | None = None) -> ExplainService:
    return ExplainService(config or load_config())
