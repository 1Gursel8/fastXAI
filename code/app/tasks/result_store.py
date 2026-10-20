"""Adım 15 — Sonuç deposu ve tekrarlayan istek önbelleği (dedup).

Sonuç deposu (kullanıcı kararı): BROKER Redis'te (noeviction), TTL ile. Bir kaydın sessizce
silinmesi, kullanıcının "pending" açıklamasını hiç alamaması demek; LRU örneği bu yüzden uygun değil.

Kayıt bir Redis hash'idir; her yazar yalnızca KENDİ alanını yazar → oku-değiştir-yaz yarışı yok:
  "request" : API'nin ilk yanıtı (karar, ön açıklama ya da pending)   — API, kuyruğa atmadan ÖNCE yazar
  "final"        : acil kuyruktaki worker'ın gerçek TreeSHAP sonucu (sunulamayan istek)  — worker yazar
  "verification" : doğrulama worker'ının sonucu (ön açıklama sunulan istek, adım 16)    — worker yazar
Değerler msgpack; SHAP vektörü float32 baytları (serialization.pack_vector).

Dedup önbelleği CACHE Redis'te (allkeys-lru). Kayıp risksizdir; bu yüzden cache Redis'e erişilemezse
hata yükseltilmez, kayıt "yok" sayılır ve istek normal yoldan işlenir.
"""
import hashlib
import logging
import os
import threading
from collections import OrderedDict

import numpy as np

from app.config import Config
from app.tasks.serialization import packb, unpackb

log = logging.getLogger(__name__)


# ------------------------------------------------------------------ bağlantılar
def broker_url(config: Config) -> str:
    return os.environ.get("FASTXAI_BROKER_URL", config.redis.broker_url)


def cache_url(config: Config) -> str:
    return os.environ.get("FASTXAI_CACHE_URL", config.redis.cache_url)


def redis_client(url: str, config: Config):
    import redis
    t = config.redis.socket_timeout_seconds
    return redis.Redis.from_url(url, socket_timeout=t, socket_connect_timeout=t)


# ------------------------------------------------------------------ sonuç deposu
class MemoryResultStore:
    """Süreç belleğinde, sınırlı boyutlu depo — YALNIZCA sync modda (adım 14 davranışı)."""

    def __init__(self, max_items: int):
        self.max_items = max_items
        self._data: OrderedDict[str, dict] = OrderedDict()
        self._lock = threading.Lock()

    def put(self, request_id: str, record: dict) -> None:
        with self._lock:
            self._data[request_id] = {"request": record, "final": None, "verification": None}
            self._data.move_to_end(request_id)
            while len(self._data) > self.max_items:
                self._data.popitem(last=False)

    def set_final(self, request_id: str, final: dict) -> None:
        with self._lock:
            self._data.setdefault(request_id, {"request": None, "final": None, "verification": None})["final"] = final

    def get(self, request_id: str) -> dict | None:
        with self._lock:
            rec = self._data.get(request_id)
            return None if rec is None else dict(rec)


class RedisResultStore:
    def __init__(self, client, prefix: str, ttl_seconds: int):
        self.r = client
        self.prefix = prefix
        self.ttl = int(ttl_seconds)

    @classmethod
    def from_config(cls, config: Config) -> "RedisResultStore":
        return cls(redis_client(broker_url(config), config), config.redis.result_key_prefix,
                   config.redis.result_ttl_seconds)

    def key(self, request_id: str) -> str:
        return self.prefix + request_id

    def _write(self, request_id: str, field: str, value: dict) -> None:
        pipe = self.r.pipeline(transaction=True)
        pipe.hset(self.key(request_id), field, packb(value))
        pipe.expire(self.key(request_id), self.ttl)           # TTL son yazımdan itibaren
        pipe.execute()

    def put(self, request_id: str, record: dict, pending: tuple | None = None) -> None:
        """pending=(anahtar, üye, skor): bekleyen doğrulama kaydı AYNI gidiş-dönüşte sıralı kümeye eklenir
        (adım 16). Kayıt ve doğrulama isteği birlikte yazılır ya da birlikte yazılamaz."""
        pipe = self.r.pipeline(transaction=True)
        pipe.hset(self.key(request_id), "request", packb(record))
        pipe.expire(self.key(request_id), self.ttl)
        if pending is not None:
            key, member, score = pending
            pipe.zadd(key, {member: score})
        pipe.execute()

    def set_final(self, request_id: str, final: dict) -> None:
        self._write(request_id, "final", final)

    def get(self, request_id: str) -> dict | None:
        raw = self.r.hgetall(self.key(request_id))
        if not raw:
            return None
        out = {"request": None, "final": None, "verification": None}
        for k, v in raw.items():
            out[k.decode()] = unpackb(v)
        return out

    def ttl_seconds(self, request_id: str) -> int:
        return int(self.r.ttl(self.key(request_id)))


def make_result_store(config: Config):
    kind = config.api.result_store
    if kind == "memory":
        if config.api.explain_mode == "async":
            raise ValueError("async modda worker sonucu yazabilmeli: api.result_store 'redis' olmalı")
        return MemoryResultStore(config.api.result_store_max_items)
    if kind == "redis":
        return RedisResultStore.from_config(config)
    raise ValueError(f"Bilinmeyen api.result_store: {kind}")


# ------------------------------------------------------------------ dedup
class DedupCache:
    """Aynı (model_version, x_model) için gerçek TreeSHAP sonucu — kısa süreli, kayıp risksiz."""

    def __init__(self, client, prefix: str, ttl_seconds: int):
        self.r = client
        self.prefix = prefix
        self.ttl = int(ttl_seconds)

    @classmethod
    def from_config(cls, config: Config) -> "DedupCache | None":
        if not config.redis.dedup_enabled:
            return None
        return cls(redis_client(cache_url(config), config), config.redis.dedup_key_prefix,
                   config.redis.cache_dedup_ttl_seconds)

    def key(self, x_model: np.ndarray, model_version: str) -> str:
        h = hashlib.sha256(model_version.encode())
        h.update(np.ascontiguousarray(x_model, dtype=np.float32).tobytes())
        return self.prefix + h.hexdigest()

    def get(self, key: str) -> dict | None:
        try:
            v = self.r.get(key)
        except Exception as e:                                    # risksiz: önbellek yok sayılır
            log.warning("dedup okunamadı (%s); istek normal yoldan işleniyor", e)
            return None
        return None if v is None else unpackb(v)

    def set(self, key: str, value: dict) -> None:
        try:
            self.r.setex(key, self.ttl, packb(value))
        except Exception as e:
            log.warning("dedup yazılamadı (%s)", e)
