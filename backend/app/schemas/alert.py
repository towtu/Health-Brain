from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AlertResponse(BaseModel):
    id: UUID
    service_id: UUID
    severity: str
    anomaly_score: float
    predicted_ttf_minutes: float | None
    contributing_metrics: dict
    message: str
    acknowledged: bool
    acknowledged_by: str | None
    resolved_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertAcknowledge(BaseModel):
    acknowledged_by: str
