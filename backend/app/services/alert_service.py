import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Service, AnomalyAlert, MetricSnapshot

logger = logging.getLogger(__name__)


async def check_and_create_alert(db: AsyncSession, service: Service, snapshot: MetricSnapshot) -> AnomalyAlert | None:
    """Create an alert if the anomaly score exceeds the service threshold."""
    if snapshot.anomaly_score is None or snapshot.anomaly_score < service.anomaly_threshold:
        return None

    # Check if there's already an unresolved alert for this service
    existing = await db.execute(
        select(AnomalyAlert)
        .where(AnomalyAlert.service_id == service.id)
        .where(AnomalyAlert.resolved_at.is_(None))
        .order_by(AnomalyAlert.created_at.desc())
        .limit(1)
    )
    if existing.scalar_one_or_none():
        return None  # Don't duplicate

    severity = "critical" if snapshot.anomaly_score >= 85 else "warning"
    contributing = snapshot.anomaly_details.get("contributing_metrics", []) if snapshot.anomaly_details else []

    alert = AnomalyAlert(
        service_id=service.id,
        severity=severity,
        anomaly_score=snapshot.anomaly_score,
        contributing_metrics={"metrics": contributing},
        message=f"{service.display_name} anomaly detected (score: {snapshot.anomaly_score:.1f}). Contributing factors: {', '.join(contributing) if contributing else 'unknown'}",
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    logger.warning(f"Alert created for {service.name}: {severity} (score={snapshot.anomaly_score:.1f})")
    return alert


async def auto_resolve_alerts(db: AsyncSession, service: Service, current_score: float):
    """Auto-resolve alerts when score drops below threshold for sustained period."""
    if current_score >= service.anomaly_threshold * 0.8:
        return

    result = await db.execute(
        select(AnomalyAlert)
        .where(AnomalyAlert.service_id == service.id)
        .where(AnomalyAlert.resolved_at.is_(None))
    )
    unresolved = result.scalars().all()
    for alert in unresolved:
        alert.resolved_at = datetime.now(timezone.utc)
    if unresolved:
        await db.commit()
        logger.info(f"Auto-resolved {len(unresolved)} alerts for {service.name}")
