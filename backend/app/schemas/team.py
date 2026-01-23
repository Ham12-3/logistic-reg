"""Team capacity related Pydantic schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TeamCapacityBase(BaseModel):
    """Base team capacity schema."""

    team_name: str = Field(..., min_length=1, max_length=50, description="Team name")
    max_capacity: int = Field(..., ge=1, le=1000, description="Maximum ticket capacity")


class TeamCapacityCreate(TeamCapacityBase):
    """Schema for creating team capacity."""

    open_ticket_count: int = Field(default=0, ge=0, description="Current open ticket count")


class TeamCapacityUpdate(BaseModel):
    """Schema for updating team capacity."""

    open_ticket_count: Optional[int] = Field(None, ge=0, description="Current open ticket count")
    max_capacity: Optional[int] = Field(None, ge=1, le=1000, description="Maximum ticket capacity")


class TeamCapacityResponse(BaseModel):
    """Schema for team capacity response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    team_name: str
    open_ticket_count: int
    max_capacity: int
    updated_at: datetime
    is_over_capacity: bool = Field(..., description="Whether team is at or over capacity")
    utilization_percent: float = Field(..., description="Utilization percentage")
