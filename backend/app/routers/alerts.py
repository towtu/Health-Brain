from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import AnomalyAlert
from app.schemas.alert import AlertResponse, AlertAcknowledge

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    service_id: UUID | None = None,
    severity: str | None = None,
    resolved: bool | None = Query(None),
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    q = select(AnomalyAlert).order_by(AnomalyAlert.created_at.desc()).limit(limit)
    if service_id:
        q = q.where(AnomalyAlert.service_id == service_id)
    if severity:
        q = q.where(AnomalyAlert.severity == severity)
    if resolved is not None:
        if resolved:
            q = q.where(AnomalyAlert.resolved_at.isnot(None))
        else:
            q = q.where(AnomalyAlert.resolved_at.is_(None))

    result = await db.execute(q)
    return result.scalars().all()


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(alert_id: UUID, body: AlertAcknowledge, db: AsyncSession = Depends(get_db)):
    alert = await db.get(AnomalyAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    alert.acknowledged_by = body.acknowledged_by
    await db.commit()
    await db.refresh(alert)
    return alert


@router.post("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(alert_id: UUID, db: AsyncSession = Depends(get_db)):
    alert = await db.get(AnomalyAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.resolved_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(alert)
    return alert
