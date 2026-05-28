"""SQLAlchemy ORM models — Data Lineage."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class LineageNode(Base):
    """Represents a node in the data lineage graph (source, transformation, or target)."""
    __tablename__ = "lineage_nodes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    pipeline_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pipelines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    node_type: Mapped[str] = mapped_column(String(32), nullable=False)  # source|transform|target
    node_name: Mapped[str] = mapped_column(String(256), nullable=False)
    node_label: Mapped[str | None] = mapped_column(String(512), nullable=True)
    node_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    pipeline: Mapped["Pipeline"] = relationship("Pipeline", back_populates="lineage_nodes")  # type: ignore[name-defined]
    outgoing_edges: Mapped[list] = relationship(
        "LineageEdge", foreign_keys="LineageEdge.source_node_id", back_populates="source_node"
    )
    incoming_edges: Mapped[list] = relationship(
        "LineageEdge", foreign_keys="LineageEdge.target_node_id", back_populates="target_node"
    )


class LineageEdge(Base):
    """Directed edge in the lineage graph."""
    __tablename__ = "lineage_edges"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lineage_nodes.id", ondelete="CASCADE"), nullable=False
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lineage_nodes.id", ondelete="CASCADE"), nullable=False
    )
    transformation_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    column_mappings: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source_node: Mapped["LineageNode"] = relationship(
        "LineageNode", foreign_keys=[source_node_id], back_populates="outgoing_edges"
    )
    target_node: Mapped["LineageNode"] = relationship(
        "LineageNode", foreign_keys=[target_node_id], back_populates="incoming_edges"
    )
