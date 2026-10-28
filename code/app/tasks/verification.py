"""Adım 16–17 — İki aşamalı açıklama modeli: örnekleme, bekleyen doğrulamalar, sevkiyat, bildirim, sayaçlar.

Akış (spec §4.1, §8.7; K17; kullanıcı kararları adım 16):
  1. API, ön açıklama SUNDUĞU istekte örnekleme kararını verir (sample_u < verification_rate).
  2. Seçilen istek için mesaj (tam x_model + gösterilen ön açıklama, K6) bekleyen doğrulamalar
     SIRALI KÜMESİNE yazılır (skor = zaman). Spec: doğrulama görevleri kuyruğa DOĞRUDAN atılmaz.
  3. ADIM 17: dispatch_verifications() — Beat her dispatch_interval_seconds'ta sevkiyat görevini ayrı bir
     kuyruğa (shap.dispatch) atar; görev KİLİT altında (redis-py lock) bir sevkiyat turu yapar:
       a) son tarihi (max_verification_delay_seconds) geçenler KOŞULSUZ, verify_batch_size'lık parçalar
          hâlinde, en eski önce sevk edilir (starvation koruması);
       b) acil kuyruk derinliği ≤ urgent_depth_threshold ise doğrulama kuyruğunda en fazla
          verify_queue_max_batches toplu iş bekleyecek kadar taze parti sevk edilir; eşik aşılırsa taze
          parti yok (geri basınç). Kayıtlar kuyruğa girene kadar son tarih denetimi kümede kalır.
     Her turun özeti bir Redis akışına yazılır (ölçüm, /health, arayüz).
     dispatch_once()/drain() (adım 16, kilitsiz) elle kullanım ve adım 16 ölçümünün yeniden üretimi için durur.
  4. Doğrulama worker'ı toplu TreeSHAP hesaplar, karşılaştırır, sonucu kayda yazar; ana neden değiştiyse
     bildirim akışına bir olay ekler; ağaç başına sayaçları artırır — hepsi TEK pipeline'da.
"""
import hashlib
import time

import numpy as np

from app.config import Config
from app.tasks.serialization import packb, unpackb

_U_DENOM = float(2 ** 64)


# ------------------------------------------------------------------ örnekleme
def sample_u(x_model: np.ndarray, seed: int) -> float:
    """Başvuru içeriğinden [0, 1) aralığında deterministik bir sayı (kullanıcı kararı, adım 16).

    Aynı başvuru her çalıştırmada aynı sayıyı alır → ölçümler tekrarlanabilir. u < oran kuralı
    sayesinde düşük oranın örneklemi yüksektekinin alt kümesidir (K17). Süreçler arasında durum yok.
    """
    h = hashlib.sha256(int(seed).to_bytes(8, "little", signed=True))
    h.update(np.ascontiguousarray(x_model, dtype=np.float32).tobytes())
    return int.from_bytes(h.digest()[:8], "little") / _U_DENOM


def is_sampled(x_model: np.ndarray, config: Config) -> bool:
    v = config.verification
    if v.strategy != "random":
        raise NotImplementedError(f"verification.strategy={v.strategy}: adım 22 deney kolu, henüz yok")
    return sample_u(x_model, v.verification_seed) < v.verification_rate


# ------------------------------------------------------------------ bekleyen doğrulama kümeleri (adım 23: öncelik)
def prioritized(config: Config) -> bool:
    return bool(getattr(config.verification, "prioritize_near_boundary", False))


def pending_key_for(config: Config, near_boundary: bool) -> str:
    """Ön açıklamanın bekleyen doğrulama kümesi: sınıra yakınsa (ve öncelik açıksa) öncelikli küme (adım 23, K27 #10)."""
    v = config.verification
    return v.pending_priority_key if (near_boundary and prioritized(config)) else v.pending_key


def pending_keys(config: Config) -> list[str]:
    """Sevkiyat sırasıyla kümeler: önce öncelikli (varsa), sonra normal. Öncelik kapalıyken de öncelikli küme okunur:
    ayar çalışırken kapatılırsa içinde kalan kayıtlar kaybolmasın."""
    v = config.verification
    pk = getattr(v, "pending_priority_key", None)
    return [pk, v.pending_key] if pk else [v.pending_key]


# ------------------------------------------------------------------ sevkiyat (adım 16: basit)
def pending_count(broker, config: Config) -> int:
    return int(sum(broker.zcard(k) for k in pending_keys(config)))


def dispatch_once(broker, celery_app, config: Config, max_items: int | None = None) -> int:
    """Bekleyen en eski en fazla max_items doğrulamayı tek bir toplu görev olarak sevk eder.

    KİLİTSİZ (adım 16): aynı anda iki sevkiyat çalışırsa aynı kayıt iki kez sevk edilebilir — sonuç yanlış
    olmaz, yalnızca bir TreeSHAP fazladan hesaplanır (spec §4.1). Adım 17: redis.lock + Beat.
    Döner: sevk edilen kayıt sayısı.
    """
    from app.tasks.celery_app import VERIFY_TASK
    n = max_items or config.queues.verify_batch_size
    picked = []                                      # (küme, üye); önce öncelikli küme (adım 23)
    for key in pending_keys(config):
        if len(picked) < n:
            picked += [(key, m) for m in broker.zrange(key, 0, n - len(picked) - 1)]
    if not picked:
        return 0
    batch = [unpackb(m) for _, m in picked]
    celery_app.send_task(VERIFY_TASK, args=[batch, time.time()], queue=config.queues.verify_name,
                         retry=config.celery.publish_retry)
    for key in {k for k, _ in picked}:               # gönderim başarılıysa sil (kayıp yok)
        broker.zrem(key, *[m for k, m in picked if k == key])
    return len(batch)


def drain(broker, celery_app, config: Config, max_batches: int = 10 ** 6) -> int:
    """Küme boşalana kadar dispatch_once (ölçümler ve komut satırı için)."""
    total = 0
    for _ in range(max_batches):
        n = dispatch_once(broker, celery_app, config)
        if n == 0:
            break
        total += n
    return total


# ------------------------------------------------------------------ sevkiyat (adım 17: kilitli, periyodik)
def _send_in_batches(broker, celery_app, config: Config, members: list) -> int:
    """members'ı ((küme, üye) çiftleri) verify_batch_size'lık görevler hâlinde sevk eder; her gönderimden SONRA
    kümesinden siler (gönderim hata verirse kayıt kümede kalır, kaybolmaz). Döner: gönderilen görev sayısı."""
    from app.tasks.celery_app import VERIFY_TASK
    size = config.queues.verify_batch_size
    n_tasks = 0
    for i in range(0, len(members), size):
        chunk = members[i:i + size]
        celery_app.send_task(VERIFY_TASK, args=[[unpackb(m) for _, m in chunk], time.time()],
                             queue=config.queues.verify_name, retry=config.celery.publish_retry)
        for key in {k for k, _ in chunk}:
            broker.zrem(key, *[m for k, m in chunk if k == key])
        n_tasks += 1
    return n_tasks


def dispatch_verifications(broker, celery_app, config: Config, now: float | None = None,
                           use_lock: bool = True) -> dict:
    """Bir sevkiyat turu (spec §4.1; adım 17 kararları). Döner ve tur akışına yazar: turun özeti.

    use_lock=False yalnızca kilit deneyi içindir (aynı mantık, kilitsiz) — çalışan sistem her zaman kilitli.
    now: son tarih hesabındaki "şimdi" (testlerde zamanı ilerletmek için); verilmezse time.time().
    """
    q, keys = config.queues, pending_keys(config)
    started = time.time()
    tick = {"ts": started, "lock_acquired": 1, "overdue": 0, "overdue_tasks": 0, "fresh": 0, "fresh_tasks": 0,
            "urgent_depth": -1, "verify_depth": -1, "backpressure": 0, "slots": 0, "pending_after": -1,
            "fresh_near": 0, "pending_near_after": -1}
    lock = None
    if use_lock:
        lock = broker.lock(q.dispatch_lock_key, timeout=q.dispatch_lock_timeout_seconds,
                           blocking_timeout=q.dispatch_lock_blocking_seconds)
        if not lock.acquire(blocking=True):
            tick["lock_acquired"] = 0                  # önceki sevkiyat hâlâ sürüyor: bu turu atla
            _record_tick(broker, config, tick)
            return tick
    try:
        deadline_ts = (now if now is not None else started) - q.max_verification_delay_seconds
        # 1) son tarihi geçenler: KOŞULSUZ (geri basınç ve kuyruk sınırı uygulanmaz)
        #    iki kümenin son tarihi geçenleri birleştirilir, en eski önce (öncelik son tarihte uygulanmaz)
        overdue = [(k, m, sc) for k in keys for m, sc in broker.zrangebyscore(k, "-inf", deadline_ts, withscores=True)]
        overdue = [(k, m) for k, m, _ in sorted(overdue, key=lambda r: r[2])]
        tick["overdue"] = len(overdue)
        tick["overdue_tasks"] = _send_in_batches(broker, celery_app, config, overdue)
        # 2) taze parti: acil kuyruk eşiğin altındaysa (geri basınç yok) ve doğrulama kuyruğunda yer varsa
        tick["urgent_depth"] = int(broker.llen(q.urgent_name))
        tick["verify_depth"] = int(broker.llen(q.verify_name))
        if tick["urgent_depth"] > q.urgent_depth_threshold:
            tick["backpressure"] = 1
        else:
            tick["slots"] = max(0, q.verify_queue_max_batches - tick["verify_depth"])
        if tick["slots"]:
            # adım 23: taze parti önce öncelikli kümeden (sınıra yakın), kalan yer normal kümeden; her kümede en eski önce
            room, fresh = tick["slots"] * q.verify_batch_size, []
            for k in keys:
                if room - len(fresh) <= 0:
                    break
                got = broker.zrangebyscore(k, f"({deadline_ts}", "+inf", start=0, num=room - len(fresh))
                if len(keys) > 1 and k == keys[0]:
                    tick["fresh_near"] = len(got)
                fresh += [(k, m) for m in got]
            tick["fresh"] = len(fresh)
            tick["fresh_tasks"] = _send_in_batches(broker, celery_app, config, fresh)
        tick["pending_after"] = int(sum(broker.zcard(k) for k in keys))
        tick["pending_near_after"] = int(broker.zcard(keys[0])) if len(keys) > 1 else 0
    finally:
        if lock is not None:
            try:
                lock.release()
            except Exception:                          # kilit süresi dolmuşsa (tur > timeout) — logla, devam
                import logging
                logging.getLogger(__name__).warning("sevkiyat kilidi bırakılamadı (süresi dolmuş olabilir)")
    tick["duration_ms"] = round((time.time() - started) * 1e3, 3)
    _record_tick(broker, config, tick)
    return tick


def _record_tick(broker, config: Config, tick: dict) -> None:
    q = config.queues
    broker.xadd(q.dispatch_tick_stream, {k: f"{v:.6f}" if isinstance(v, float) else str(v) for k, v in tick.items()},
                maxlen=q.dispatch_tick_maxlen, approximate=True)


def read_ticks(broker, config: Config, count: int | None = None) -> list[dict]:
    """Sevkiyat turları, eskiden yeniye (ölçüm ve /health)."""
    rows = broker.xrange(config.queues.dispatch_tick_stream, count=count) if count is None else \
        list(reversed(broker.xrevrange(config.queues.dispatch_tick_stream, count=count)))
    return [{k.decode(): float(v) for k, v in f.items()} for _, f in rows]


# ------------------------------------------------------------------ sayaçlar ve bildirimler
COUNTERS = ("n_verified", "n_top1_changed", "n_topk_set_changed", "n_topk_order_changed", "n_failed")


def metrics_key(config: Config, tree_kind: str) -> str:
    return config.verification.metrics_key_prefix + tree_kind


def read_metrics(broker, config: Config) -> dict:
    """Ağaç başına canlı tutarsızlık sayaçları (/health ve ölçümler)."""
    out = {}
    for kind in ("accept", "reject"):
        raw = {k.decode(): float(v) for k, v in broker.hgetall(metrics_key(config, kind)).items()}
        n = raw.get("n_verified", 0.0)
        out[kind] = {**{c: int(raw.get(c, 0)) for c in COUNTERS},
                     "critical_discrepancy_rate": round(raw.get("n_top1_changed", 0) / n, 4) if n else None,
                     "mean_cosine": round(raw.get("sum_cosine", 0) / n, 4) if n else None}
    return out


def read_notifications(broker, config: Config, count: int = 100) -> list[dict]:
    """En yeni bildirimler (arayüz, adım 24). Olaylar: request_id, tree_kind, ana nedenin eski/yeni hâli."""
    rows = broker.xrevrange(config.verification.notification_stream, count=count)
    return [{"id": i.decode(), **{k.decode(): v.decode() for k, v in f.items()}} for i, f in rows]


def reset_state(broker, config: Config) -> None:
    """Ölçümler öncesi: bekleyen doğrulamalar, sayaçlar ve bildirimler temizlenir."""
    broker.delete(*pending_keys(config), config.verification.notification_stream,
                  metrics_key(config, "accept"), metrics_key(config, "reject"), config.queues.dispatch_tick_stream)


if __name__ == "__main__":
    import sys
    from app.config import load_config
    from app.tasks.celery_app import make_celery
    from app.tasks.result_store import broker_url, redis_client
    cfg = load_config()
    r = redis_client(broker_url(cfg), cfg)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "once":
        print("sevk edilen:", dispatch_once(r, make_celery(cfg), cfg))
    elif cmd == "drain":
        print("sevk edilen:", drain(r, make_celery(cfg), cfg))
    elif cmd == "tick":                                  # adım 17: tek bir kilitli sevkiyat turu (elle)
        print(dispatch_verifications(r, make_celery(cfg), cfg))
    elif cmd == "status":
        last = read_ticks(r, cfg, count=1)
        print({"bekleyen": pending_count(r, cfg), "dogrulama_kuyrugu": r.llen(cfg.queues.verify_name),
               "acil_kuyruk": r.llen(cfg.queues.urgent_name), "son_sevkiyat_turu": last[0] if last else None,
               "sayaclar": read_metrics(r, cfg), "bildirim": r.xlen(cfg.verification.notification_stream)})
    else:
        sys.exit("kullanım: python -m app.tasks.verification once|drain|tick|status")
