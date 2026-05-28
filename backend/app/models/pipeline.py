"""SQLAlchemy ORM models — Pipeline and PipelineVersion."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.database import Base


class PipelineStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"
    ERROR = "error"


class PipelineType(str, enum.Enum):
    FULL_LOAD = "full_load"
    INCREMENTAL = "incremental"
    STREAMING = "streaming"
    SNAPSHOT = "snapshot"


class Pipeline(Base):
    __tablename__ = "pipelines"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PipelineStatus.DRAFT, index=True
    )
    pipeline_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PipelineType.FULL_LOAD
    )

    # Generated artifacts
    generated_sql: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_dag_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    dag_id: Mapped[str | None] = mapped_column(String(256), nullable=True, unique=True)
    schedule_interval: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Source / Target configuration
    source_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    target_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    transformation_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    validation_rules: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Retry settings
    retry_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    retry_delay_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    timeout_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    # Ownership
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Schema drift detection
    enable_schema_drift_detection: Mapped[bool] = mapped_column(Boolean, default=True)
    last_schema_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="pipelines")  # type: ignore[name-defined]
    executions: Mapped[list] = relationship("Execution", back_populates="pipeline", lazy="select")
    lineage_nodes: Mapped[list] = relationship("LineageNode", back_populates="pipeline", lazy="select")

    def __repr__(self) -> str:
        return f"<Pipeline id={self.id} name={self.name} status={self.status}>"


class PipelineCollaborator(Base):
    """Tracks users assigned to a pipeline by an admin for review/collaboration."""
    __tablename__ = "pipeline_collaborators"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    pipeline_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pipelines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
