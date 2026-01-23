"""Feature engineering service for tickets."""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.db.models import Ticket
from app.schemas.ticket import CustomerHistory


class FeatureService:
    """Service for computing ticket features."""

    def __init__(self, db: Session):
        """Initialize the feature service.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def compute_time_open_minutes(
        self,
        created_at: datetime,
        resolved_at: Optional[datetime] = None,
    ) -> int:
        """Compute time open in minutes.

        Args:
            created_at: When the ticket was created.
            resolved_at: When the ticket was resolved (or None if still open).

        Returns:
            Time open in minutes.
        """
        end_time = resolved_at or datetime.utcnow()
        delta = end_time - created_at
        return max(0, int(delta.total_seconds() / 60))

    def get_customer_history(
        self,
        customer_id: str,
        exclude_ticket_id: Optional[int] = None,
        lookback_days: int = 30,
    ) -> CustomerHistory:
        """Get customer history features.

        Args:
            customer_id: The customer identifier.
            exclude_ticket_id: Optional ticket ID to exclude from history.
            lookback_days: Number of days to look back.

        Returns:
            CustomerHistory object with computed features.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)

        # Build base query
        query = self.db.query(Ticket).filter(
            and_(
                Ticket.customer_id == customer_id,
                Ticket.created_at >= cutoff_date,
            )
        )

        if exclude_ticket_id:
            query = query.filter(Ticket.id != exclude_ticket_id)

        tickets = query.all()

        if not tickets:
            return CustomerHistory(
                ticket_count_30d=0,
                last_breach_flag=False,
                avg_resolution_time_minutes=None,
            )

        # Compute features
        ticket_count = len(tickets)

        # Get last breach flag (most recent ticket before current)
        sorted_tickets = sorted(tickets, key=lambda t: t.created_at, reverse=True)
        last_breach_flag = sorted_tickets[0].breach_sla if sorted_tickets else False

        # Compute average resolution time
        resolution_times = [
            t.resolution_time_minutes
            for t in tickets
            if t.resolution_time_minutes is not None
        ]
        avg_resolution = (
            sum(resolution_times) / len(resolution_times) if resolution_times else None
        )

        return CustomerHistory(
            ticket_count_30d=ticket_count,
            last_breach_flag=last_breach_flag,
            avg_resolution_time_minutes=avg_resolution,
        )

    def prepare_features_for_prediction(
        self,
        customer_id: str,
        category: str,
        customer_tier: str,
        text: str,
        created_at: Optional[datetime] = None,
        ticket_id: Optional[int] = None,
    ) -> dict:
        """Prepare all features needed for prediction.

        Args:
            customer_id: The customer identifier.
            category: Ticket category.
            customer_tier: Customer tier level.
            text: Ticket description text.
            created_at: When the ticket was created (defaults to now).
            ticket_id: Optional ticket ID to exclude from history.

        Returns:
            Dictionary of features ready for model input.
        """
        created_at = created_at or datetime.utcnow()
        time_open = self.compute_time_open_minutes(created_at)
        history = self.get_customer_history(customer_id, exclude_ticket_id=ticket_id)

        return {
            "category": category,
            "customer_tier": customer_tier,
            "text": text,
            "time_open_minutes": time_open,
            "ticket_count_30d": history.ticket_count_30d,
            "last_breach_flag": int(history.last_breach_flag),
            "avg_resolution_time_minutes": history.avg_resolution_time_minutes or 0.0,
        }

    @staticmethod
    def get_tier_sla_multiplier(customer_tier: str) -> float:
        """Get SLA multiplier based on customer tier.

        Higher tier customers have stricter SLAs.

        Args:
            customer_tier: Customer tier level.

        Returns:
            SLA multiplier (lower = stricter SLA).
        """
        multipliers = {
            "platinum": 0.5,  # 50% of base SLA
            "gold": 0.75,  # 75% of base SLA
            "silver": 1.0,  # 100% of base SLA
            "bronze": 1.5,  # 150% of base SLA
        }
        return multipliers.get(customer_tier.lower(), 1.0)

    @staticmethod
    def get_category_base_priority(category: str) -> str:
        """Get base priority for a category.

        Args:
            category: Ticket category.

        Returns:
            Base priority (P1-P4).
        """
        priority_map = {
            "security": "P1",
            "bug": "P2",
            "technical": "P2",
            "billing": "P3",
            "feature_request": "P4",
            "general": "P3",
            "account": "P3",
            "integration": "P2",
        }
        return priority_map.get(category.lower(), "P3")
