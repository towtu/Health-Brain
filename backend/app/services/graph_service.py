import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Service, ServiceDependency, MetricSnapshot
from app.schemas.graph import GraphResponse, GraphNode, GraphEdge

logger = logging.getLogger(__name__)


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


async def build_graph(db: AsyncSession) -> GraphResponse:
    """Build the full service dependency graph with current health data."""
    services_result = await db.execute(select(Service))
    services = services_result.scalars().all()

    deps_result = await db.execute(select(ServiceDependency))
    deps = deps_result.scalars().all()

    nodes = []
    for svc in services:
        # Get latest metric snapshot
        latest = await db.execute(
            select(MetricSnapshot)
            .where(MetricSnapshot.service_id == svc.id)
            .order_by(MetricSnapshot.timestamp.desc())
            .limit(1)
        )
        snapshot = latest.scalar_one_or_none()

        score = snapshot.anomaly_score if snapshot else None
        metrics = snapshot.metrics if snapshot else None

        nodes.append(GraphNode(
            id=str(svc.id),
            name=svc.name,
            display_name=svc.display_name,
            tier=svc.tier,
            anomaly_score=score or 0.0,
            health_status=_health_status(score),
            metrics=metrics,
        ))

    edges = [
        GraphEdge(
            source=str(dep.source_service_id),
            target=str(dep.target_service_id),
            dependency_type=dep.dependency_type,
            weight=dep.weight,
        )
        for dep in deps
    ]

    return GraphResponse(nodes=nodes, edges=edges)
