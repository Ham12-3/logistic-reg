"""API routes for SLA Guard."""
import hashlib
import json
import time
from datetime import datetime, timedelta
from math import ceil
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import verify_api_key
from app.core.config import settings
from app.core.logging import get_logger
from app.db import AuditLog, TeamCapacity, Ticket, get_db, init_db
from app.ml import ModelPredictor, ModelTrainer, SyntheticDataGenerator
from app.schemas import (
    CustomerHistory,
    HealthResponse,
    MetricsResponse,
    PredictionRequest,
    PredictionResponse,
    TeamCapacityCreate,
    TeamCapacityResponse,
    TeamCapacityUpdate,
    TicketCreate,
    TicketListResponse,
    TicketResponse,
    TicketUpdate,
    TicketWithHistory,
    TrainingResponse,
)
from app.services import FeatureService, RoutingService, TicketService

logger = get_logger(__name__)
router = APIRouter()

# Global predictor instance
_predictor: Optional[ModelPredictor] = None
_start_time = time.time()
_prediction_count = 0


def get_predictor() -> ModelPredictor:
    """Get or create the global predictor instance."""
    global _predictor
    if _predictor is None:
        _predictor = ModelPredictor()
        _predictor.load_models()
    return _predictor


# ============================================================================
# Health and Metrics
# ============================================================================


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint."""
    # Check database
    try:
        db.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    predictor = get_predictor()

    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        version="1.0.0",
        database=db_status,
        models_loaded=predictor.is_loaded,
        breach_model_version=predictor.loaded_version if predictor.is_loaded else None,
        escalation_model_version=predictor.loaded_version if predictor.is_loaded else None,
    )


@router.get("/metrics", response_model=MetricsResponse, tags=["System"])
async def get_metrics(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Get system metrics."""
    global _prediction_count

    ticket_service = TicketService(db)
    stats = ticket_service.get_ticket_stats()

    # Get predictions in last hour
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    predictions_last_hour = (
        db.query(AuditLog).filter(AuditLog.timestamp >= one_hour_ago).count()
    )

    return MetricsResponse(
        total_predictions=_prediction_count,
        total_tickets=stats["total_tickets"],
        predictions_last_hour=predictions_last_hour,
        avg_breach_probability=stats["avg_breach_probability"],
        high_risk_tickets=stats["high_risk_tickets"],
        model_version=settings.model_version,
        uptime_seconds=time.time() - _start_time,
    )


# ============================================================================
# Ticket CRUD
# ============================================================================


@router.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tickets"],
)
async def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Create a new support ticket."""
    ticket_service = TicketService(db)
    ticket = ticket_service.create_ticket(ticket_data)
    logger.info("ticket_created", ticket_id=ticket.id, customer_id=ticket.customer_id)
    return ticket


@router.get("/tickets", response_model=TicketListResponse, tags=["Tickets"])
async def list_tickets(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    category: Optional[str] = Query(None, description="Filter by category"),
    customer_tier: Optional[str] = Query(None, description="Filter by customer tier"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    status: Optional[str] = Query(None, description="Filter by status"),
    assigned_team: Optional[str] = Query(None, description="Filter by assigned team"),
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """List tickets with filters and pagination."""
    ticket_service = TicketService(db)
    tickets, total = ticket_service.get_tickets(
        page=page,
        page_size=page_size,
        category=category,
        customer_tier=customer_tier,
        priority=priority,
        status=status,
        assigned_team=assigned_team,
    )

    # Compute time_open_minutes for each ticket
    ticket_responses = []
    for ticket in tickets:
        response = TicketResponse.model_validate(ticket)
        response.time_open_minutes = response.computed_time_open_minutes
        ticket_responses.append(response)

    return TicketListResponse(
        tickets=ticket_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total > 0 else 1,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketWithHistory, tags=["Tickets"])
async def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Get a specific ticket by ID with customer history."""
    ticket_service = TicketService(db)
    ticket = ticket_service.get_ticket(ticket_id)

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found",
        )

    feature_service = FeatureService(db)
    history = feature_service.get_customer_history(
        ticket.customer_id, exclude_ticket_id=ticket_id
    )

    response = TicketWithHistory.model_validate(ticket)
    response.time_open_minutes = response.computed_time_open_minutes
    response.customer_history = history

    return response


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
async def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Update a ticket."""
    ticket_service = TicketService(db)
    ticket = ticket_service.update_ticket(ticket_id, ticket_data)

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found",
        )

    logger.info("ticket_updated", ticket_id=ticket_id)
    return ticket


@router.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Tickets"])
async def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Delete a ticket."""
    ticket_service = TicketService(db)
    if not ticket_service.delete_ticket(ticket_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found",
        )

    logger.info("ticket_deleted", ticket_id=ticket_id)


# ============================================================================
# Predictions
# ============================================================================


@router.post("/predict", response_model=PredictionResponse, tags=["Predictions"])
async def predict(
    request: PredictionRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Make predictions for a ticket."""
    global _prediction_count

    predictor = get_predictor()
    if not predictor.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not loaded. Please train models first using POST /train",
        )

    feature_service = FeatureService(db)
    routing_service = RoutingService(db)

    # Prepare features
    features = feature_service.prepare_features_for_prediction(
        customer_id=request.customer_id,
        category=request.category,
        customer_tier=request.customer_tier,
        text=request.text,
        created_at=request.created_at,
        ticket_id=request.ticket_id,
    )

    # Make prediction
    prediction = predictor.predict(
        features=features,
        routing_service=routing_service,
        ticket_id=request.ticket_id,
    )

    # Create audit log
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()[:16]
    audit_log = AuditLog(
        ticket_id=request.ticket_id or 0,
        model_version=prediction.model_version,
        breach_model_version=prediction.model_version,
        escalation_model_version=prediction.model_version,
        breach_probability=prediction.breach_probability,
        escalation_probability=prediction.escalation_probability,
        recommended_priority=prediction.recommended_priority,
        recommended_team=prediction.recommended_team,
        top_drivers=json.dumps([d.model_dump() for d in prediction.top_drivers]),
        api_key_hash=api_key_hash,
    )
    db.add(audit_log)
    db.commit()

    # Update ticket if ID provided
    if request.ticket_id:
        ticket = db.query(Ticket).filter(Ticket.id == request.ticket_id).first()
        if ticket:
            ticket.breach_probability = prediction.breach_probability
            ticket.escalation_probability = prediction.escalation_probability
            ticket.recommended_priority = prediction.recommended_priority
            ticket.recommended_team = prediction.recommended_team
            db.commit()

    _prediction_count += 1

    return prediction


@router.post("/train", response_model=TrainingResponse, tags=["Training"])
async def train_models(
    n_samples: int = Query(20000, ge=1000, le=100000, description="Number of training samples"),
    version: str = Query("v1", description="Model version"),
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Train ML models (local development only).

    This endpoint generates synthetic data and trains the breach and escalation models.
    """
    if not settings.debug:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Training is only available in debug mode",
        )

    logger.info("training_requested", n_samples=n_samples, version=version)

    # Generate synthetic data
    generator = SyntheticDataGenerator(seed=42)
    df = generator.generate_dataset(n_samples=n_samples)

    # Train models
    trainer = ModelTrainer()
    result = trainer.train(df, version=version)

    # Reload predictor with new models
    global _predictor
    _predictor = ModelPredictor()
    _predictor.load_models(version=version)

    return result


# ============================================================================
# Team Capacity
# ============================================================================


@router.get("/teams", response_model=list[TeamCapacityResponse], tags=["Teams"])
async def list_teams(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """List all teams with their capacity."""
    routing_service = RoutingService(db)
    teams = routing_service.get_all_team_capacities()

    return [
        TeamCapacityResponse(
            id=team.id,
            team_name=team.team_name,
            open_ticket_count=team.open_ticket_count,
            max_capacity=team.max_capacity,
            updated_at=team.updated_at,
            is_over_capacity=team.is_over_capacity,
            utilization_percent=team.utilization_percent,
        )
        for team in teams
    ]


@router.post(
    "/teams",
    response_model=TeamCapacityResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Teams"],
)
async def create_team(
    team_data: TeamCapacityCreate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Create a new team capacity record."""
    existing = db.query(TeamCapacity).filter(
        TeamCapacity.team_name == team_data.team_name
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Team '{team_data.team_name}' already exists",
        )

    team = TeamCapacity(
        team_name=team_data.team_name,
        open_ticket_count=team_data.open_ticket_count,
        max_capacity=team_data.max_capacity,
    )
    db.add(team)
    db.commit()
    db.refresh(team)

    return TeamCapacityResponse(
        id=team.id,
        team_name=team.team_name,
        open_ticket_count=team.open_ticket_count,
        max_capacity=team.max_capacity,
        updated_at=team.updated_at,
        is_over_capacity=team.is_over_capacity,
        utilization_percent=team.utilization_percent,
    )


@router.patch("/teams/{team_name}", response_model=TeamCapacityResponse, tags=["Teams"])
async def update_team(
    team_name: str,
    team_data: TeamCapacityUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Update team capacity."""
    team = db.query(TeamCapacity).filter(TeamCapacity.team_name == team_name).first()

    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Team '{team_name}' not found",
        )

    if team_data.open_ticket_count is not None:
        team.open_ticket_count = team_data.open_ticket_count
    if team_data.max_capacity is not None:
        team.max_capacity = team_data.max_capacity

    db.commit()
    db.refresh(team)

    return TeamCapacityResponse(
        id=team.id,
        team_name=team.team_name,
        open_ticket_count=team.open_ticket_count,
        max_capacity=team.max_capacity,
        updated_at=team.updated_at,
        is_over_capacity=team.is_over_capacity,
        utilization_percent=team.utilization_percent,
    )


# ============================================================================
# Analytics
# ============================================================================


@router.get("/analytics/categories", tags=["Analytics"])
async def get_categories_analytics(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Get ticket counts by category."""
    ticket_service = TicketService(db)
    return ticket_service.get_tickets_by_category()


@router.get("/analytics/breach-risk", tags=["Analytics"])
async def get_breach_risk_analytics(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Get breach risk distribution."""
    ticket_service = TicketService(db)
    return ticket_service.get_breach_risk_distribution()


@router.get("/analytics/stats", tags=["Analytics"])
async def get_stats(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Get overall ticket statistics."""
    ticket_service = TicketService(db)
    return ticket_service.get_ticket_stats()
