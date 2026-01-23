"""SQLAlchemy database models."""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Ticket(Base):
    """Support ticket model."""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Core ticket fields
    customer_id: Mapped[str] = mapped_column(String(100), index=True)
    category: Mapped[str] = mapped_column(String(50), index=True)
    customer_tier: Mapped[str] = mapped_column(String(20), index=True)  # bronze, silver, gold, platinum
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)  # open, in_progress, resolved, closed
    assigned_team: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    current_priority: Mapped[str] = mapped_column(String(10), default="P3")  # P1, P2, P3, P4

    # Resolution fields
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resolution_time_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # SLA fields
    sla_target_minutes: Mapped[int] = mapped_column(Integer, default=240)  # Default 4 hours
    breach_sla: Mapped[bool] = mapped_column(Boolean, default=False)
    escalated: Mapped[bool] = mapped_column(Boolean, default=False)

    # Prediction fields (stored after prediction)
    breach_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    escalation_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommended_priority: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    recommended_team: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Relationships
    audit_logs: Mapped[list["AuditLog"]] = relationship("AuditLog", back_populates="ticket")

    def __repr__(self) -> str:
        return f"<Ticket(id={self.id}, customer_id={self.customer_id}, status={self.status})>"


class TeamCapacity(Base):
    """Team capacity tracking for workload balancing."""

    __tablename__ = "team_capacity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    team_name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    open_ticket_count: Mapped[int] = mapped_column(Integer, default=0)
    max_capacity: Mapped[int] = mapped_column(Integer, default=50)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    @property
    def is_over_capacity(self) -> bool:
        """Check if team is over capacity."""
        return self.open_ticket_count >= self.max_capacity

    @property
    def utilization_percent(self) -> float:
        """Get utilization percentage."""
        if self.max_capacity == 0:
            return 100.0
        return (self.open_ticket_count / self.max_capacity) * 100

    def __repr__(self) -> str:
        return f"<TeamCapacity(team={self.team_name}, {self.open_ticket_count}/{self.max_capacity})>"


class AuditLog(Base):
    """Audit log for tracking predictions and decisions."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    # Reference to ticket
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickets.id"), index=True)

    # Model information
    model_version: Mapped[str] = mapped_column(String(20))
    breach_model_version: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    escalation_model_version: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Prediction scores
    breach_probability: Mapped[float] = mapped_column(Float)
    escalation_probability: Mapped[float] = mapped_column(Float)

    # Decisions made
    recommended_priority: Mapped[str] = mapped_column(String(10))
    recommended_team: Mapped[str] = mapped_column(String(50))

    # Feature drivers (stored as JSON string)
    top_drivers: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Request metadata
    request_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    api_key_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    # Relationships
    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, ticket_id={self.ticket_id}, breach_prob={self.breach_probability:.2f})>"
