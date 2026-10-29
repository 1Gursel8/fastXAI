"""Adım 14–15 — Tek bir başvurunun uçtan uca işlenmesi (servis katmanı, HTTP'den bağımsız).

Akış (spec §4, §8.7 FAZ 1 davranışı):
  ham alanlar → deterministik temizlik (adım 1) → one-hot (adım 3) → XGBoost kararı
  → X_index (adım 8) → DualTreeRouter (adım 11, K15 kapısı)
    • served → ön açıklama (centroid_shap), stage "preliminary", source "cache"  — TreeSHAP YOK
    • miss / kapıdan geçmedi:
        api.explain_mode = "async" (adım 15, varsayılan): dedup önbelleğinde varsa "final" hemen;
            yoksa kayıt sonuç deposuna yazılır, mesaj ACİL kuyruğa atılır, yanıt "pending" (anında)
        api.explain_mode = "sync"  (adım 14, referans): TreeSHAP aynı istekte, stage "final"

Sonuç deposu: async modda broker Redis (TTL 48 sa), sync modda istenirse süreç belleği.
Ön açıklamaların arka plan doğrulaması adım 16'da eklenecek.
"""
import logging
import threading
import time
import uuid
from collections import deque

import numpy as np
import pandas as pd

from app.config import Config, load_config

log = logging.getLogger(__name__)


class InputError(ValueError):
    """İstemci hatası (HTTP 422)."""


class BackendUnavailable(RuntimeError):
    """Broker / sonuç deposu erişilemiyor (HTTP 503). İstek sessizce kaybolmaz; istemci yeniden dener."""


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
        # Adım 22 (K19): cache.enabled = false → KD-Tree / önbellek YOK (S1: sync, S2: async); router yüklenmez
        self.cache_enabled = bool(getattr(config.cache, "enabled", True))
        self.router = load_router(config, self.model_version) if self.cache_enabled else None
        # Adım 22 sınıra-yakınlık kolu (K14, spec güvenlik mekanizması): karar sınırına yakın başvuruya ön açıklama yok
        self.boundary_gate = bool(getattr(config.cache, "boundary_gate", False)) and self.cache_enabled
        # Adım 23 (K27 #10): sınıra yakın ön açıklamaların doğrulaması öne alınır → bant genişliği burada da gerekir
        self.prioritize_near = bool(getattr(config.verification, "prioritize_near_boundary", False)) and self.cache_enabled
        self.band_delta = None
        if self.boundary_gate or self.prioritize_near:
            from app.models.decision import load_record
            self.band_delta = float(load_record(config, self.model_version)["band"]["delta"])
        self.engine = ShapEngine.from_config(self.model, config)
        self.feature_names = self.model.feature_names
        # Ham girdi alanları = önişleme girdisi − adım 1'de türetilen bayrak
        self.raw_columns = [c for c in self.pre.numeric_columns if c != ANOMALY_FLAG_COLUMN] + list(self.pre.categories)
        self.yes_no = set(config.preprocessing.yes_no_columns)
        from app.api.fast_path import FastRowTransformer
        self.fast = FastRowTransformer(config, self.pre, self.scaler) if config.api.fast_path else None
        from app.tasks.result_store import DedupCache, make_result_store
        self.mode = config.api.explain_mode
        if self.mode not in ("async", "sync"):
            raise ValueError(f"Bilinmeyen api.explain_mode: {self.mode}")
        self.store = make_result_store(config)
        self.dedup = DedupCache.from_config(config) if self.mode == "async" else None
        self.celery = None
        if self.mode == "async":
            from app.tasks.celery_app import make_celery
            self.celery = make_celery(config)
        self.warm_up_report = self.warm_up() if (self.mode == "async" and config.api.warm_up_connections) else None
        self.stats = RollingStats(config.api.health_window_seconds)
        # Adım 24 (K29 E): istek başına sistem seçimi — yalnızca arayüz yığınında (varsayılan kapalı)
        self.allow_system_override = bool(getattr(config.api, "allow_system_override", False))
        self.started_at = time.time()
        self.load_seconds = round(time.perf_counter() - t0, 2)
        log.info("ExplainService hazır: model %s, %s centroid, %.2f s (mod %s, önbellek %s)", self.model_version,
                 sum(len(t.centroids) for t in self.router.index.values()) if self.router else 0, self.load_seconds,
                 self.mode, "açık" if self.cache_enabled else "KAPALI")

    def warm_up(self) -> dict:
        """Bağlantıları servis açılırken kur (adım 15 eki): ilk istek ~21 ms yerine normal sürede döner.

        Ölçüm (step15_results.md §8): ilk send_task ~35 ms sürüyordu — broker bağlantısı, kuyruk tanımı
        (SADD) ve Celery'nin sonuç arka ucunu (bizde devre dışı) tembel yüklemesi. Mesaj GÖNDERİLMEZ.
        Broker erişilemezse servis yine açılır (istekler 503 alır); durum /health'te görünür.
        """
        t0 = time.perf_counter()
        out = {"broker": False, "queue_declared": False, "celery_backend": False, "cache": None}
        try:
            self.store.r.ping()
            out["broker"] = True
            queue = self.celery.amqp.queues[self.config.queues.urgent_name]
            with self.celery.producer_or_acquire() as producer:
                producer.connection.ensure_connection(max_retries=1)
                producer.maybe_declare(queue)
            out["queue_declared"] = True
            self.celery.backend                                   # tembel yüklemeyi şimdi yap
            out["celery_backend"] = True
        except Exception as e:
            log.warning("bağlantı ısıtma başarısız (broker): %s", e)
            out["error"] = str(e)
        if self.dedup is not None:
            try:
                out["cache"] = bool(self.dedup.r.ping())
            except Exception as e:                                # cache risksiz: yalnızca uyar
                out["cache"] = False
                log.warning("bağlantı ısıtma: cache Redis erişilemiyor (%s)", e)
        out["seconds"] = round(time.perf_counter() - t0, 4)
        return out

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
    def _system_plan(self, system: str | None) -> tuple[bool, str]:
        """Döner: (önbellek kullanılır mı, açıklama modu). system=None → servisin kendi ayarı (ölçümler).

        Adım 24 (K29 E, yalnızca api.allow_system_override): S1 = önbellek yok + TreeSHAP istekte (sync);
        S2 = önbellek yok + acil kuyruk (async); S3 = Fast-XAI (önbellek + iki aşamalı model)."""
        if system is None:
            return self.router is not None, self.mode
        if not self.allow_system_override:
            raise InputError("system seçimi bu serviste kapalı (api.allow_system_override: false)")
        if system == "S1":
            return False, "sync"
        if system == "S2":
            if self.mode != "async":
                raise InputError("S2 asenkron mod gerektirir (api.explain_mode: async)")
            return False, "async"
        if system == "S3":
            if self.router is None or self.mode != "async":
                raise InputError("S3 önbellek ve asenkron mod gerektirir")
            return True, "async"
        raise InputError(f"Bilinmeyen system: {system!r} (S1 | S2 | S3)")

    def predict_and_explain(self, features: dict, application_id: str | None = None,
                            force_treeshap: bool = False, system: str | None = None) -> dict:
        """force_treeshap=True: önbelleği atlayıp her zaman TreeSHAP hesaplar — YALNIZCA ölçüm içindir
        (önbelleksiz baseline ile karşılaştırma, benchmark/api_examples.py). API bu seçeneği açmaz.
        system: adım 24 arayüzü (bkz. _system_plan); None iken davranış adım 23 ile aynı."""
        from app.models.decision import ACCEPTED, REJECTED

        use_cache, mode = self._system_plan(system)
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
        near_boundary = False
        if not use_cache:                                         # S1 / S2: önbellek yok
            from app.core.router import CacheResult, DualTreeRouter
            res = CacheResult(DualTreeRouter.tree_kind_for(decision), False, False, -1, float("inf"), None, None)
        else:
            res = self.router.query(decision, x_index)
            if (self.boundary_gate or self.prioritize_near) and res.is_served:
                from app.models.decision import is_near_boundary
                near_boundary = bool(is_near_boundary(np.array([p]), self.threshold, self.band_delta)[0])
                if near_boundary and self.boundary_gate:
                    res.is_served, res.shap = False, None
        t["cache"] = time.perf_counter() - t2

        request_id = str(uuid.uuid4())
        explanation = {"tree_kind": res.tree_kind, "centroid_id": res.centroid_id if res.is_hit else None,
                       "centroid_margin": None if res.centroid_margin is None else round(res.centroid_margin, 4)}
        not_served_reason = ("forced_baseline" if force_treeshap else
                             "cache_disabled" if not use_cache else
                             "miss" if not res.is_hit else
                             "near_boundary" if (near_boundary and self.boundary_gate) else "gated_by_margin")
        shap_vec, enqueue, pending, verification_status = None, False, None, "not_applicable"
        if res.is_served and not force_treeshap:
            shap_vec, stage, source, verified = res.shap, "preliminary", "cache", False
            explanation["served_reason"] = "hit_and_margin_gate"
            if mode == "async":                                   # ADIM 16: iki aşamalı model
                from app.tasks.serialization import packb, shap_message
                from app.tasks.verification import is_sampled
                if is_sampled(x[0], self.config):
                    now = time.time()
                    msg = shap_message(request_id, x[0], self.model_version, res.tree_kind,
                                       enqueued_at=now, preliminary_shap=res.shap)
                    from app.tasks.verification import pending_key_for
                    pending = (pending_key_for(self.config, near_boundary), packb(msg), now)
                    verification_status = "queued"
                    if self.prioritize_near:
                        explanation["verification_priority"] = "near_boundary" if near_boundary else "normal"
                else:
                    verification_status = "not_sampled"           # verification_rate < 1 (K17)
        elif mode == "sync" or force_treeshap:
            t3 = time.perf_counter()
            shap_vec = self.engine.explain(x)[0]                  # adım 14 yolu (referans)
            t["treeshap"] = time.perf_counter() - t3
            stage, source, verified = "final", "computed", True
            explanation["served_reason"] = not_served_reason
        else:                                                     # ADIM 15: acil kuyruk
            explanation["served_reason"] = not_served_reason
            t3 = time.perf_counter()
            dedup_key = self.dedup.key(x[0], self.model_version) if self.dedup is not None else None
            cached = self.dedup.get(dedup_key) if dedup_key is not None else None
            t["dedup"] = time.perf_counter() - t3
            if cached is not None:                                # aynı vektör kısa süre önce hesaplandı
                from app.tasks.serialization import unpack_vector
                shap_vec, stage, source, verified = unpack_vector(cached["shap"]), "final", "computed", True
                explanation["dedup"] = True
            else:
                stage, source, verified, enqueue = "pending", "computed", False, True

        if system is not None:
            explanation["system"] = system
        explanation.update({"stage": stage, "source": source, "is_verified": verified,
                            "verification_status": verification_status,
                            "top_reasons": None if shap_vec is None else self.top_reasons(shap_vec, x[0])})
        self.stats.record(res.is_hit, res.is_served)
        response = {
            "request_id": request_id, "application_id": application_id,
            "decision": decision, "probability": round(p, 6), "model_version": self.model_version,
            "explanation": explanation,
            "warnings": {"unseen_categories": unseen} if unseen else {},
            "timings_ms": {},
        }
        from app.tasks.serialization import pack_vector
        t4 = time.perf_counter()
        try:
            # Kayıt kuyruğa atmadan ÖNCE yazılır: worker sonucu hiçbir zaman eksik bir kayda yazmaz.
            # Doğrulama kaydı (adım 16) kayıtla AYNI gidiş-dönüşte bekleyen doğrulamalar kümesine eklenir.
            record = {**response, "shap": pack_vector(shap_vec), "created_at": time.time()}
            if pending is not None:
                self.store.put(request_id, record, pending=pending)
            else:
                self.store.put(request_id, record)
            if enqueue:
                self._enqueue_urgent(request_id, x[0], res.tree_kind)
        except BackendUnavailable:
            raise
        except Exception as e:
            log.error("istek %s kaydedilemedi / kuyruğa atılamadı: %s", request_id, e)
            raise BackendUnavailable(f"sonuç deposu ya da kuyruk erişilemiyor: {e}") from e
        t["store_enqueue"] = time.perf_counter() - t4
        t["total"] = time.perf_counter() - t0
        response["timings_ms"] = {k: round(v * 1e3, 3) for k, v in t.items()}
        return response

    def _enqueue_urgent(self, request_id: str, x_model: np.ndarray, tree_kind: str) -> None:
        from app.tasks.celery_app import URGENT_TASK
        from app.tasks.serialization import shap_message
        msg = shap_message(request_id, x_model, self.model_version, tree_kind, enqueued_at=time.time())
        self.celery.send_task(URGENT_TASK, args=[msg], queue=self.config.queues.urgent_name,
                              retry=self.config.celery.publish_retry)

    def top_reasons(self, shap_vec: np.ndarray, x_model: np.ndarray) -> list[dict]:
        from app.tasks.shap_engine import top_reasons
        return top_reasons(shap_vec, x_model, self.feature_names, self.config.api.top_k)

    def get_explanation(self, request_id: str) -> dict | None:
        """Kayıt + worker sonuçlarını birleştirir.

        • sunulamayan istek: acil worker'ın "final" alanı gelince stage final (adım 15)
        • ön açıklama sunulan istek: doğrulama worker'ının "verification" alanı gelince stage final;
          top_reasons artık kullanıcının KENDİ gerçek açıklaması; was_updated = ana neden değişti (adım 16)
        """
        rec = self.store.get(request_id)
        if rec is None or rec["request"] is None:
            return None
        req, final, ver = rec["request"], rec["final"], rec.get("verification")
        e = req["explanation"]
        out = {"request_id": request_id, "decision": req["decision"], "stage": e["stage"],
               "source": e["source"], "is_verified": e["is_verified"],
               "verification_status": e.get("verification_status", "not_applicable"),
               "was_updated": False, "discrepancy": None, "top_reasons": e["top_reasons"]}
        if final is not None and e["stage"] == "pending":
            if final.get("status") == "done":
                out.update({"stage": "final", "is_verified": True, "top_reasons": final["top_reasons"],
                            "completed_in_ms": round((final["completed_at"] - req["created_at"]) * 1e3, 3),
                            "created_at": req["created_at"], "completed_at": final["completed_at"],
                            "timings_ms": final["timings_ms"]})
            else:
                out.update({"stage": "failed", "error": final.get("error")})
        if ver is not None and e["stage"] == "preliminary":
            if ver.get("status") == "done":
                out.update({"stage": "final", "is_verified": True, "verification_status": "verified",
                            "was_updated": ver["was_updated"], "discrepancy": ver["discrepancy"],
                            "preliminary_top_reasons": e["top_reasons"], "top_reasons": ver["top_reasons"],
                            "verified_in_ms": round((ver["completed_at"] - req["created_at"]) * 1e3, 3),
                            "created_at": req["created_at"], "verified_at": ver["completed_at"],
                            # adım 24: doğrulamanın süre ayrıntısı (arayüz); alan eklemesi, eski okuyucular etkilenmez
                            "verification_timings_ms": ver.get("timings_ms"), "verify_batch_size": ver.get("batch_size")})
            else:
                out.update({"verification_status": "failed", "error": ver.get("error")})
        return out

    def health(self) -> dict:
        import psutil
        proc = psutil.Process()
        return {
            "status": "ok", "model_version": self.model_version,
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_mb": round(proc.memory_info().rss / 1e6, 1),
            "cache_enabled": self.cache_enabled,
            "boundary_gate": self.boundary_gate,
            "tree_size": {k: int(len(t.centroids)) for k, t in self.router.index.items()} if self.router else None,
            "margin_gate": {k: self.router.gate_for(k) for k in self.router.index} if self.router else None,
            "uptime_seconds": round(time.time() - self.started_at, 1),
            "load_seconds": self.load_seconds,
            "explain_mode": self.mode,
            "warm_up": self.warm_up_report,
            **self.stats.snapshot(),
            **self._queue_health(),
        }

    def _selected_features(self) -> list[str]:
        try:
            from app.pipeline.feature_selection import load_selected_features
            return load_selected_features(self.config)
        except Exception:
            return []

    def about(self) -> dict:
        """Adım 24 "Hakkında" (K23 #6): etkin ayarlar config'ten ve çalışan servisten (elle yazılmaz)."""
        import platform
        import sys
        from importlib import metadata

        c = self.config
        engine = {"selected": c.engine.selected, "leaf_size": int(c.kdtree.leaf_size),
                  "epsilon": float(getattr(c.kdtree, "epsilon", 0.0) or 0.0)}
        if self.router is not None:
            impl = {k: type(t).__name__ for k, t in self.router.trees.items()}
            engine["implementation"] = impl
            engine["fallback_to_scipy"] = c.engine.selected == "cpp_custom" and any(
                "Cpp" not in v for v in impl.values())
        try:
            from app.core import _kdtree_cpp as m
            engine["cpp_compiler"], engine["cpp_build_flags"] = m.compiler, m.build_flags
        except ImportError:
            engine["cpp_compiler"] = None
        index = None
        if self.router is not None:
            index = {"d": int(self.router.d),
                     "features": self._selected_features(),
                     "threshold_squared": {k: float(v) for k, v in self.router.threshold_squared.items()},
                     "tree_size": {k: int(len(t.centroids)) for k, t in self.router.index.items()},
                     "margin_gate": {k: self.router.gate_for(k) for k in self.router.index}}
        def sect(name):
            obj = getattr(c, name, None)
            return obj.to_dict() if hasattr(obj, "to_dict") else obj
        versions = {"python": sys.version.split()[0], "platform": platform.platform()}
        for pkg in ("numpy", "pandas", "xgboost", "shap", "scipy", "fastapi", "uvicorn", "celery", "redis", "msgpack"):
            try:
                versions[pkg] = metadata.version(pkg)
            except metadata.PackageNotFoundError:
                versions[pkg] = None
        return {"model_version": self.model_version, "decision_threshold": float(self.threshold),
                "band_delta": self.band_delta, "explain_mode": self.mode, "cache_enabled": self.cache_enabled,
                "allow_system_override": self.allow_system_override, "engine": engine, "index": index,
                "config": {k: sect(k) for k in ("kdtree", "cache", "clustering", "verification", "queues", "redis",
                                                  "decision", "api", "feature_selection", "centroid_pool")},
                "versions": versions, "load_seconds": self.load_seconds}

    def _queue_health(self) -> dict:
        """Acil kuyruk derinliği ve broker belleği (spec §4.1: %80 üstünde uyarı)."""
        if self.mode != "async":
            return {}
        try:
            r = self.store.r
            mem = r.info("memory")
            used, cap = int(mem["used_memory"]), int(mem["maxmemory"])
            ratio = used / cap if cap else None
            warn = ratio is not None and ratio >= self.config.redis.broker_memory_warn_ratio
            if warn:
                log.warning("broker Redis belleği %%%.0f dolu", ratio * 100)
            from app.tasks.verification import pending_count, read_metrics, read_ticks
            last = read_ticks(r, self.config, count=1)
            dispatch = None if not last else {           # adım 17: son sevkiyat turu (Beat çalışıyor mu?)
                "last_tick_age_seconds": round(time.time() - last[0]["ts"], 2),
                "interval_seconds": self.config.queues.dispatch_interval_seconds,
                **{k: int(last[0][k]) for k in ("overdue", "fresh", "backpressure", "urgent_depth", "pending_after")}}
            verification = {"pending": pending_count(r, self.config), "dispatch": dispatch,
                            "verify_queue_depth": int(r.llen(self.config.queues.verify_name)),
                            "notifications": int(r.xlen(self.config.verification.notification_stream)),
                            "verification_rate": self.config.verification.verification_rate,
                            "live": read_metrics(r, self.config)}
            return {"verification": verification,
                    "broker": {"ok": True, "urgent_queue_depth": int(r.llen(self.config.queues.urgent_name)),
                               "used_mb": round(used / 2**20, 2), "memory_ratio": None if ratio is None else round(ratio, 4),
                               "memory_warning": warn}}
        except Exception as e:
            return {"broker": {"ok": False, "error": str(e)}}


def build_service(config: Config | None = None, explain_mode: str | None = None,
                  result_store: str | None = None) -> ExplainService:
    """explain_mode / result_store verilirse config'in üzerine yazılır (ör. adım 14 ölçümleri: sync + memory)."""
    config = config or load_config()
    if explain_mode is not None:
        config.api.explain_mode = explain_mode
    if result_store is not None:
        config.api.result_store = result_store
    return ExplainService(config)
