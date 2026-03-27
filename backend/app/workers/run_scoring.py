import asyncio
import logging

from sqlalchemy import select

from app.workers.celery_app import celery
from app.database import async_session
from app.models import Service, MetricSnapshot
from app.services.alert_service import check_and_create_alert, auto_resolve_alerts

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery.task(name="app.workers.run_scoring.score_all_services")
def score_all_services():
    """Check latest scores and create/resolve alerts."""
    async def _score():
        async with async_session() as db:
            result = await db.execute(select(Service))
            services = result.scalars().all()

            for svc in services:
                latest = await db.execute(
                    select(MetricSnapshot)
                    .where(MetricSnapshot.service_id == svc.id)
                    .order_by(MetricSnapshot.timestamp.desc())
                    .limit(1)
                )
                snapshot = latest.scalar_one_or_none()
                if not snapshot or snapshot.anomaly_score is None:
                    continue

                await check_and_create_alert(db, svc, snapshot)
                await auto_resolve_alerts(db, svc, snapshot.anomaly_score)

    _run_async(_score())
