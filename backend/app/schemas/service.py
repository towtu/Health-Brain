from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ServiceCreate(BaseModel):
    name: str
    display_name: str
    tier: str = "standard"
    service_type: str = "mock"
    metrics_config: dict = {}
    anomaly_threshold: float = 70.0


class ServiceUpdate(BaseModel):
    display_name: str | None = None
    tier: str | None = None
    metrics_config: dict | None = None
    anomaly_threshold: float | None = None


class ServiceResponse(BaseModel):
    id: UUID
    name: str
    display_name: str
    tier: str
    service_type: str
    metrics_config: dict
    anomaly_threshold: float
    created_at: datetime
    updated_at: datetime
    current_anomaly_score: float | None = None
    health_status: str = "unknown"

    model_config = {"from_attributes": True}


class ServiceHealthResponse(BaseModel):
    service_id: UUID
    name: str
    display_name: str
    tier: str
    anomaly_score: float | None
    health_status: str
    metrics: dict | None
    anomaly_details: dict | None
    predicted_ttf_minutes: float | None
    last_updated: datetime | None
