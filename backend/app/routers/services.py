from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Service, MetricSnapshot
from app.schemas.service import ServiceCreate, ServiceUpdate, ServiceResponse, ServiceHealthResponse
from app.ml.scorer import _score_history
from app.ml.predictor import predict_ttf

router = APIRouter(prefix="/api/services", tags=["services"])


def _health_status(score: float | None) -> str:
    if score is None:
        return "unknown"
    if score < 30:
        return "healthy"
    if score < 50:
        return "degraded"
    if score < 70:
        return "warning"
    return "critical"


@router.get("", response_model=list[ServiceResponse])
async def list_services(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service))
    services = result.scalars().all()

    responses = []
    for svc in services:
        latest = await db.execute(
            select(MetricSnapshot)
            .where(MetricSnapshot.service_id == svc.id)
            .order_by(MetricSnapshot.timestamp.desc())
            .limit(1)
        )
        snapshot = latest.scalar_one_or_none()
        score = snapshot.anomaly_score if snapshot else None

        resp = ServiceResponse.model_validate(svc)
        resp.current_anomaly_score = score
        resp.health_status = _health_status(score)
        responses.append(resp)

    return responses


@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(service_id: UUID, db: AsyncSession = Depends(get_db)):
    svc = await db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    latest = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.service_id == svc.id)
        .order_by(MetricSnapshot.timestamp.desc())
        .limit(1)
    )
    snapshot = latest.scalar_one_or_none()
    score = snapshot.anomaly_score if snapshot else None

    resp = ServiceResponse.model_validate(svc)
    resp.current_anomaly_score = score
    resp.health_status = _health_status(score)
    return resp


@router.post("", response_model=ServiceResponse, status_code=201)
async def create_service(body: ServiceCreate, db: AsyncSession = Depends(get_db)):
    svc = Service(**body.model_dump())
    db.add(svc)
    await db.commit()
    await db.refresh(svc)
    return ServiceResponse.model_validate(svc)


@router.put("/{service_id}", response_model=ServiceResponse)
async def update_service(service_id: UUID, body: ServiceUpdate, db: AsyncSession = Depends(get_db)):
    svc = await db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    for key, val in body.model_dump(exclude_unset=True).items():
        setattr(svc, key, val)
    await db.commit()
    await db.refresh(svc)
    return ServiceResponse.model_validate(svc)


@router.delete("/{service_id}", status_code=204)
async def delete_service(service_id: UUID, db: AsyncSession = Depends(get_db)):
    svc = await db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    await db.delete(svc)
    await db.commit()


@router.get("/{service_id}/health", response_model=ServiceHealthResponse)
async def get_service_health(service_id: UUID, db: AsyncSession = Depends(get_db)):
    svc = await db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    latest = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.service_id == svc.id)
        .order_by(MetricSnapshot.timestamp.desc())
        .limit(1)
    )
    snapshot = latest.scalar_one_or_none()

    score = snapshot.anomaly_score if snapshot else None
    history = _score_history.get(svc.name, [])
    ttf = predict_ttf(history, failure_threshold=svc.anomaly_threshold) if history else None

    return ServiceHealthResponse(
        service_id=svc.id,
        name=svc.name,
        display_name=svc.display_name,
        tier=svc.tier,
        anomaly_score=score,
        health_status=_health_status(score),
        metrics=snapshot.metrics if snapshot else None,
        anomaly_details=snapshot.anomaly_details if snapshot else None,
        predicted_ttf_minutes=ttf,
        last_updated=snapshot.timestamp if snapshot else None,
    )


@router.get("/{service_id}/history")
async def get_service_history(
    service_id: UUID,
    minutes: int = 60,
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timedelta, timezone
    svc = await db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    result = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.service_id == svc.id)
        .where(MetricSnapshot.timestamp >= since)
        .order_by(MetricSnapshot.timestamp.asc())
    )
    snapshots = result.scalars().all()

    return [
        {
            "timestamp": s.timestamp.isoformat(),
            "metrics": s.metrics,
            "anomaly_score": s.anomaly_score,
        }
        for s in snapshots
    ]
