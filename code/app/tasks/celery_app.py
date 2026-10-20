"""Adım 15 — Celery uygulaması (broker = BROKER Redis, noeviction).

Worker'lar (ayrı havuzlar, ayrı süreçler; yerelde: python -m app.tasks.workers_local start):
  acil hat      : -Q shap.urgent  (queues.urgent_workers adet, -P solo)
  doğrulama hattı: -Q shap.verify (queues.verify_workers adet, -P solo; adım 16)
Beat ile periyodik sevkiyat adım 17'de.

Serileştirme: task_serializer + result_serializer + accept_content ÜÇÜ BİRDEN msgpack (spec §4, §9:
yalnızca birini değiştirmek sessizce JSON'a düşer). Sonuç arka ucu (result backend) YOK: görevler
sonucu Celery üzerinden döndürmez, doğrudan sonuç deposuna yazar (app/tasks/result_store.py).
"""
from celery import Celery

from app.config import load_config
from app.tasks.result_store import broker_url

URGENT_TASK = "fastxai.compute_shap"          # acil kuyruk: sunulamayan istek (adım 15)
VERIFY_TASK = "fastxai.verify_batch"          # doğrulama kuyruğu: ön açıklamaların toplu doğrulaması (adım 16)


def make_celery(config=None) -> Celery:
    config = config or load_config()
    app = Celery("fastxai", broker=broker_url(config), include=["app.tasks.celery_tasks"])
    c = config.celery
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
        task_routes={URGENT_TASK: {"queue": config.queues.urgent_name},
                     VERIFY_TASK: {"queue": config.queues.verify_name}},
        worker_hijack_root_logger=False,
    )
    return app


app = make_celery()
