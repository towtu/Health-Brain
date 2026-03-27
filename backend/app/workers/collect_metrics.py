import asyncio
import logging

from app.workers.celery_app import celery
from app.database import async_session
from app.services.metric_collector import collect_all_metrics

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery.task(name="app.workers.collect_metrics.collect_all")
def collect_all():
    """Collect metrics from all registered services."""
    async def _collect():
        async with async_session() as db:
            snapshots = await collect_all_metrics(db)
            logger.info(f"Collected {len(snapshots)} metric snapshots")
            return len(snapshots)

    return _run_async(_collect())
