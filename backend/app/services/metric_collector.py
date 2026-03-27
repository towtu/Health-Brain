"""Unified metric collector — routes to real Vercel/Supabase/Render collectors or mock exporter."""
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Service, MetricSnapshot
from app.ml.scorer import compute_anomaly_score
from app.services.vercel_collector import collect_vercel_metrics
from app.services.supabase_collector import collect_supabase_metrics
from app.services.render_collector import collect_render_metrics

logger = logging.getLogger(__name__)


async def collect_mock_metrics(service_name: str) -> dict:
    """Fetch metrics from the mock-exporter service."""
    url = f"{settings.mock_exporter_url}/metrics/{service_name}"
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()


async def collect_metrics_for_service(db: AsyncSession, service: Service) -> MetricSnapshot | None:
    """Collect metrics from the appropriate source based on service type."""
    try:
        if service.service_type == "mock":
            metrics = await collect_mock_metrics(service.name)
        elif service.service_type == "vercel":
            metrics = await collect_vercel_metrics(service.name)
        elif service.service_type == "supabase":
            metrics = await collect_supabase_metrics(service.name)
        elif service.service_type == "render":
            metrics = await collect_render_metrics(service.name)
        else:
            logger.warning(f"Unknown service type: {service.service_type} for {service.name}")
            return None

        if not metrics:
            logger.warning(f"No metrics collected for {service.name}")
            return None

    except Exception as e:
        logger.error(f"Error collecting metrics for {service.name}: {e}")
        return None

    # Run anomaly scoring
    result = compute_anomaly_score(service.name, service.tier, metrics)

    snapshot = MetricSnapshot(
        service_id=service.id,
        timestamp=datetime.now(timezone.utc),
        metrics=metrics,
        anomaly_score=result["anomaly_score"],
        anomaly_details=result["details"],
    )
    db.add(snapshot)
    await db.commit()
    await db.refresh(snapshot)

    return snapshot


async def collect_all_metrics(db: AsyncSession) -> list[MetricSnapshot]:
    """Collect metrics for all registered services."""
    result = await db.execute(select(Service))
    services = result.scalars().all()
    snapshots = []

    for service in services:
        snapshot = await collect_metrics_for_service(db, service)
        if snapshot:
            snapshots.append(snapshot)

    return snapshots
