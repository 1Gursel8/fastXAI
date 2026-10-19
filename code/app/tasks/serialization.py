"""Adım 15 — MessagePack serileştirme (spec §4: JSON DEĞİL; K6: mesaj tam ham x_model'i taşır).

Vektörler msgpack'e float listesi olarak değil, float32 baytları olarak konur:
  • bit düzeyinde kayıpsız (NaN, −0,0 dahil) — worker'ın hesapladığı SHAP, API'nin aynı satır için
    hesaplayacağı SHAP ile birebir aynı olmalı;
  • küçük ve hızlı: 249 sütun = 996 bayt (float listesi ~2,2 KB).
Celery mesajı yalnızca msgpack'in doğal tiplerini taşır (dict, str, float, bytes, None).
"""
import msgpack
import numpy as np

VECTOR_DTYPE = np.float32
MESSAGE_FIELDS = ("request_id", "x_model", "model_version", "tree_kind", "preliminary_shap", "enqueued_at")


def pack_vector(a: np.ndarray | None) -> bytes | None:
    if a is None:
        return None
    return np.ascontiguousarray(a, dtype=VECTOR_DTYPE).ravel().tobytes()


def unpack_vector(b: bytes | None) -> np.ndarray | None:
    if b is None:
        return None
    return np.frombuffer(b, dtype=VECTOR_DTYPE).copy()


def packb(obj) -> bytes:
    """kombu'nun msgpack serileştiricisiyle aynı ayarlar (bytes ≠ str korunur)."""
    return msgpack.packb(obj, use_bin_type=True)


def unpackb(b: bytes):
    return msgpack.unpackb(b, raw=False)


def shap_message(request_id: str, x_model: np.ndarray, model_version: str, tree_kind: str,
                 enqueued_at: float, preliminary_shap: np.ndarray | None = None) -> dict:
    """Acil kuyruk / doğrulama görevi mesajı (K6). Ham CSV kaydı ya da sözlük GÖNDERİLMEZ."""
    if tree_kind not in ("accept", "reject"):
        raise ValueError(f"Geçersiz tree_kind: {tree_kind}")
    return {"request_id": request_id, "x_model": pack_vector(x_model), "model_version": model_version,
            "tree_kind": tree_kind, "preliminary_shap": pack_vector(preliminary_shap),
            "enqueued_at": float(enqueued_at)}


def parse_shap_message(msg: dict) -> dict:
    missing = [f for f in MESSAGE_FIELDS if f not in msg]
    if missing:
        raise ValueError(f"Eksik mesaj alanları: {missing}")
    return {**msg, "x_model": unpack_vector(msg["x_model"]),
            "preliminary_shap": unpack_vector(msg["preliminary_shap"])}
