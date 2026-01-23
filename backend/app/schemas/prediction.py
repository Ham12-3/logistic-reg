"""Prediction-related Pydantic schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FeatureDriver(BaseModel):
    """A feature that drives the prediction."""

    feature_name: str = Field(..., description="Name of the feature")
    coefficient: float = Field(..., description="Model coefficient value")
    contribution: str = Field(..., description="Direction of contribution (positive/negative)")
    description: str = Field(..., description="Human-readable description")


class PredictionRequest(BaseModel):
    """Schema for prediction request."""

    ticket_id: Optional[int] = Field(None, description="Existing ticket ID to predict for")
    customer_id: str = Field(..., min_length=1, max_length=100, description="Customer identifier")
    category: str = Field(..., description="Ticket category")
    customer_tier: str = Field(..., description="Customer tier level")
    text: str = Field(..., min_length=1, description="Ticket description text")
    created_at: Optional[datetime] = Field(None, description="Ticket creation time (defaults to now)")


class PredictionResponse(BaseModel):
    """Schema for prediction response."""

    ticket_id: Optional[int] = Field(None, description="Ticket ID if provided")
    breach_probability: float = Field(..., ge=0, le=1, description="Probability of SLA breach")
    escalation_probability: float = Field(..., ge=0, le=1, description="Probability of escalation needed")
    recommended_priority: str = Field(..., description="Recommended priority (P1-P4)")
    recommended_team: str = Field(..., description="Recommended team assignment")
    top_drivers: list[FeatureDriver] = Field(..., description="Top features driving the prediction")
    model_version: str = Field(..., description="Version of the model used")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Prediction timestamp")


class TrainingMetrics(BaseModel):
    """Metrics from model training."""

    model_type: str = Field(..., description="Type of model (breach/escalation)")
    roc_auc: float = Field(..., description="ROC AUC score")
    precision: float = Field(..., description="Precision score")
    recall: float = Field(..., description="Recall score")
    f1_score: float = Field(..., description="F1 score")
    confusion_matrix: list[list[int]] = Field(..., description="Confusion matrix")
    training_samples: int = Field(..., description="Number of training samples")
    test_samples: int = Field(..., description="Number of test samples")


class TrainingResponse(BaseModel):
    """Schema for training response."""

    model_config = ConfigDict(from_attributes=True)

    success: bool = Field(..., description="Whether training was successful")
    model_version: str = Field(..., description="Version of the trained model")
    breach_metrics: TrainingMetrics = Field(..., description="Breach model metrics")
    escalation_metrics: TrainingMetrics = Field(..., description="Escalation model metrics")
    training_duration_seconds: float = Field(..., description="Total training duration")
    message: str = Field(..., description="Status message")
