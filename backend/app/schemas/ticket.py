"""Ticket-related Pydantic schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CustomerHistory(BaseModel):
    """Customer history features for a ticket."""

    ticket_count_30d: int = Field(default=0, description="Number of tickets in last 30 days")
    last_breach_flag: bool = Field(default=False, description="Whether last ticket breached SLA")
    avg_resolution_time_minutes: Optional[float] = Field(
        default=None, description="Average resolution time in minutes"
    )


class TicketBase(BaseModel):
    """Base ticket schema with common fields."""

    customer_id: str = Field(..., min_length=1, max_length=100, description="Customer identifier")
    category: str = Field(
        ...,
        description="Ticket category",
        examples=["technical", "billing", "security", "feature_request", "bug", "general"],
    )
    customer_tier: str = Field(
        ...,
        description="Customer tier level",
        examples=["bronze", "silver", "gold", "platinum"],
    )
    text: str = Field(..., min_length=1, description="Ticket description text")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Validate category is one of the allowed values."""
        allowed = ["technical", "billing", "security", "feature_request", "bug", "general", "account", "integration"]
        if v.lower() not in allowed:
            raise ValueError(f"Category must be one of: {', '.join(allowed)}")
        return v.lower()

    @field_validator("customer_tier")
    @classmethod
    def validate_tier(cls, v: str) -> str:
        """Validate customer tier is one of the allowed values."""
        allowed = ["bronze", "silver", "gold", "platinum"]
        if v.lower() not in allowed:
            raise ValueError(f"Customer tier must be one of: {', '.join(allowed)}")
        return v.lower()


class TicketCreate(TicketBase):
    """Schema for creating a new ticket."""

    status: str = Field(default="open", description="Initial ticket status")
    current_priority: str = Field(default="P3", description="Initial priority")
    sla_target_minutes: int = Field(default=240, ge=1, description="SLA target in minutes")


class TicketUpdate(BaseModel):
    """Schema for updating an existing ticket."""

    category: Optional[str] = None
    customer_tier: Optional[str] = None
    text: Optional[str] = None
    status: Optional[str] = None
    assigned_team: Optional[str] = None
    current_priority: Optional[str] = None
    resolved_at: Optional[datetime] = None
    breach_sla: Optional[bool] = None
    escalated: Optional[bool] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """Validate status is one of the allowed values."""
        if v is None:
            return v
        allowed = ["open", "in_progress", "resolved", "closed"]
        if v.lower() not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v.lower()

    @field_validator("current_priority")
    @classmethod
    def validate_priority(cls, v: Optional[str]) -> Optional[str]:
        """Validate priority is one of the allowed values."""
        if v is None:
            return v
        allowed = ["P1", "P2", "P3", "P4"]
        if v.upper() not in allowed:
            raise ValueError(f"Priority must be one of: {', '.join(allowed)}")
        return v.upper()


class TicketResponse(BaseModel):
    """Schema for ticket response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    customer_id: str
    category: str
    customer_tier: str
    text: str
    status: str
    assigned_team: Optional[str]
    current_priority: str
    resolved_at: Optional[datetime]
    resolution_time_minutes: Optional[int]
    sla_target_minutes: int
    breach_sla: bool
    escalated: bool
    breach_probability: Optional[float]
    escalation_probability: Optional[float]
    recommended_priority: Optional[str]
    recommended_team: Optional[str]
    time_open_minutes: Optional[int] = None

    @property
    def computed_time_open_minutes(self) -> int:
        """Compute time open in minutes from created_at."""
        if self.resolved_at:
            delta = self.resolved_at - self.created_at
        else:
            delta = datetime.utcnow() - self.created_at
        return int(delta.total_seconds() / 60)


class TicketWithHistory(TicketResponse):
    """Ticket response with customer history."""

    customer_history: CustomerHistory


class TicketListResponse(BaseModel):
    """Schema for paginated ticket list response."""

    tickets: list[TicketResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
