from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class MetricSnapshotResponse(BaseModel):
    id: int
    service_id: UUID
    timestamp: datetime
    metrics: dict
    anomaly_score: float | None
    anomaly_details: dict | None

    model_config = {"from_attributes": True}
