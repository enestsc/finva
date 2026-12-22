"""
Celery Uygulama — Finva Görev Kuyruğu
--------------------------------------
Phase 0: Temel yapı kurulumu.
Phase 3'te ajan görevleri burada tanımlanacak.
"""

from celery import Celery
from celery.signals import worker_ready
from app.core.config import settings


celery_app = Celery(
    "finva",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.notifications",
    ],
)

# Upstash / rediss:// için SSL ayarları
_is_tls = settings.REDIS_URL.startswith("rediss://")
_ssl_opts: dict = {}
if _is_tls:
    import ssl
    _ssl_opts = {
        "broker_use_ssl": {"ssl_cert_reqs": ssl.CERT_NONE},
        "redis_backend_use_ssl": {"ssl_cert_reqs": ssl.CERT_NONE},
    }

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Istanbul",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    beat_schedule={
        "daily-notification-check": {
            "task": "finva.notifications.daily_check",
            "schedule": 60 * 60 * 24,
        }
    },
    **_ssl_opts,
)


@worker_ready.connect
def check_reminders_on_start(**_: object) -> None:
    """Acilista bir kez kontrol et; ayni gun ayni bildirim tekrar eklenmez."""
    celery_app.send_task("finva.notifications.daily_check")


@celery_app.task(name="finva.health_check")
def health_check() -> dict:
    """Celery worker sağlık kontrolü."""
    return {"status": "ok", "worker": "finva-celery"}
