import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.compat import UUID, JSONB


class Service(Base):
    __tablename__ = "services"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    tier: Mapped[str] = mapped_column(String(20), nullable=False, default="standard")
    service_type: Mapped[str] = mapped_column(String(50), nullable=False, default="mock")
    metrics_config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    anomaly_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    dependencies_out = relationship("ServiceDependency", foreign_keys="ServiceDependency.source_service_id", back_populates="source", cascade="all, delete-orphan")
    dependencies_in = relationship("ServiceDependency", foreign_keys="ServiceDependency.target_service_id", back_populates="target", cascade="all, delete-orphan")
    metrics = relationship("MetricSnapshot", back_populates="service", cascade="all, delete-orphan")
    alerts = relationship("AnomalyAlert", back_populates="service", cascade="all, delete-orphan")


class ServiceDependency(Base):
    __tablename__ = "service_dependencies"
    __table_args__ = (UniqueConstraint("source_service_id", "target_service_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_service_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    target_service_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    dependency_type: Mapped[str] = mapped_column(String(50), nullable=False, default="calls")
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    source = relationship("Service", foreign_keys=[source_service_id], back_populates="dependencies_out")
    target = relationship("Service", foreign_keys=[target_service_id], back_populates="dependencies_in")
