"""Common Pydantic schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Current timestamp")
    database: str = Field(..., description="Database connection status")
    models_loaded: bool = Field(..., description="Whether ML models are loaded")
    breach_model_version: Optional[str] = Field(None, description="Loaded breach model version")
    escalation_model_version: Optional[str] = Field(None, description="Loaded escalation model version")


class MetricsResponse(BaseModel):
    """Basic metrics response."""

    total_predictions: int = Field(..., description="Total predictions made")
    total_tickets: int = Field(..., description="Total tickets in system")
    predictions_last_hour: int = Field(..., description="Predictions in last hour")
    avg_breach_probability: Optional[float] = Field(None, description="Average breach probability")
    high_risk_tickets: int = Field(..., description="Tickets with breach prob >= 0.6")
    model_version: str = Field(..., description="Current model version")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code for programmatic handling")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
