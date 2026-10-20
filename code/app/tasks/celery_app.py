"""Adım 15 — Celery uygulaması (broker = BROKER Redis, noeviction).

Worker'lar (ayrı havuzlar, ayrı süreçler; yerelde: python -m app.tasks.workers_local start):
  acil hat      : -Q shap.urgent  (queues.urgent_workers adet, -P solo)
  doğrulama hattı: -Q shap.verify (queues.verify_workers adet, -P solo; adım 16)
  sevkiyat       : -Q shap.dispatch (1 adet, -P solo, modeli YÜKLEMEZ; adım 17)
  Beat           : celery beat — her queues.dispatch_interval_seconds'ta sevkiyat görevini shap.dispatch'e atar.
Sevkiyat görevi acil kuyruğa (varsayılan kuyruk) DÜŞMEMELİ: acil kuyruk dolduğunda kendisi de bekler ve son
tarihi geçenleri sevk edemezdi (adım 17 kararı). Bu yüzden ayrı kuyruk + task_routes + beat "options".

Serileştirme: task_serializer + result_serializer + accept_content ÜÇÜ BİRDEN msgpack (spec §4, §9:
yalnızca birini değiştirmek sessizce JSON'a düşer). Sonuç arka ucu (result backend) YOK: görevler
sonucu Celery üzerinden döndürmez, doğrudan sonuç deposuna yazar (app/tasks/result_store.py).
"""
from celery import Celery

from app.config import load_config
from app.tasks.result_store import broker_url

URGENT_TASK = "fastxai.compute_shap"          # acil kuyruk: sunulamayan istek (adım 15)
VERIFY_TASK = "fastxai.verify_batch"          # doğrulama kuyruğu: ön açıklamaların toplu doğrulaması (adım 16)
DISPATCH_TASK = "fastxai.dispatch_verifications"   # sevkiyat kuyruğu: kilitli periyodik sevkiyat turu (adım 17)


def make_celery(config=None) -> Celery:
    config = config or load_config()
    app = Celery("fastxai", broker=broker_url(config), include=["app.tasks.celery_tasks"])
    c, q = config.celery, config.queues
    app.conf.update(
        task_serializer="msgpack",
        result_serializer="msgpack",
        accept_content=["msgpack"],
        task_ignore_result=True,
        result_backend=None,
        task_acks_late=c.task_acks_late,
        worker_prefetch_multiplier=c.worker_prefetch_multiplier,
        broker_transport_options={"visibility_timeout": c.visibility_timeout_seconds},
        broker_connection_retry_on_startup=True,
        task_default_queue=config.queues.urgent_name,
        task_routes={URGENT_TASK: {"queue": q.urgent_name},
                     VERIFY_TASK: {"queue": q.verify_name},
                     DISPATCH_TASK: {"queue": q.dispatch_name}},
        # Beat (adım 17): süresi geçen tur mesajı çalıştırılmaz (sevkiyat worker'ı bir süre kapalı kalırsa
        # birikmiş turlar art arda koşmasın — bir sonraki tur zaten güncel durumu işler).
        beat_schedule={"dispatch-verifications": {
            "task": DISPATCH_TASK, "schedule": float(q.dispatch_interval_seconds),
            "options": {"queue": q.dispatch_name, "expires": float(q.dispatch_interval_seconds)}}},
        worker_hijack_root_logger=False,
    )
    return app


app = make_celery()
