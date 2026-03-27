from uuid import UUID

from pydantic import BaseModel


class GraphNode(BaseModel):
    id: str
    name: str
    display_name: str
    tier: str
    anomaly_score: float | None = 0.0
    health_status: str = "unknown"
    metrics: dict | None = None


class GraphEdge(BaseModel):
    source: str
    target: str
    dependency_type: str
    weight: float


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
