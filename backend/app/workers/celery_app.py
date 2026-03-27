from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery = Celery("health_brain", broker=settings.celery_broker_url)

celery.conf.update(
    result_backend=settings.redis_url,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "collect-metrics-every-15s": {
            "task": "app.workers.collect_metrics.collect_all",
            "schedule": 15.0,
        },
        "run-scoring-every-15s": {
            "task": "app.workers.run_scoring.score_all_services",
            "schedule": 15.0,
        },
        "retrain-models-weekly": {
            "task": "app.workers.retrain_models.retrain_all",
            "schedule": crontab(hour=2, minute=0, day_of_week=0),
        },
    },
)

celery.autodiscover_tasks(["app.workers"])
