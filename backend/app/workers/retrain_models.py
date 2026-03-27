import asyncio
import logging

from sqlalchemy import select

from app.workers.celery_app import celery
from app.database import async_session
from app.models import Service, MetricSnapshot
from app.ml.scorer import get_detector

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery.task(name="app.workers.retrain_models.retrain_all")
def retrain_all():
    """Retrain Isolation Forest models for all services."""
    async def _retrain():
        async with async_session() as db:
            result = await db.execute(select(Service))
            services = result.scalars().all()

            for svc in services:
                metrics_result = await db.execute(
                    select(MetricSnapshot)
                    .where(MetricSnapshot.service_id == svc.id)
                    .order_by(MetricSnapshot.timestamp.desc())
                    .limit(5000)
                )
                snapshots = metrics_result.scalars().all()
                metric_rows = [s.metrics for s in snapshots if s.metrics]

                if not metric_rows:
                    continue

                detector = get_detector(svc.name)
                result = detector.train(metric_rows)
                logger.info(f"Retrained {svc.name}: {result}")

    _run_async(_retrain())
