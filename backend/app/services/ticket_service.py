"""Ticket CRUD service."""
from datetime import datetime
from typing import Optional

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.db.models import Ticket
from app.schemas.ticket import TicketCreate, TicketUpdate


class TicketService:
    """Service for ticket CRUD operations."""

    def __init__(self, db: Session):
        """Initialize the ticket service.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def create_ticket(self, ticket_data: TicketCreate) -> Ticket:
        """Create a new ticket.

        Args:
            ticket_data: Ticket creation data.

        Returns:
            Created Ticket object.
        """
        ticket = Ticket(
            customer_id=ticket_data.customer_id,
            category=ticket_data.category,
            customer_tier=ticket_data.customer_tier,
            text=ticket_data.text,
            status=ticket_data.status,
            current_priority=ticket_data.current_priority,
            sla_target_minutes=ticket_data.sla_target_minutes,
        )
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_ticket(self, ticket_id: int) -> Optional[Ticket]:
        """Get a ticket by ID.

        Args:
            ticket_id: Ticket ID.

        Returns:
            Ticket object or None if not found.
        """
        return self.db.query(Ticket).filter(Ticket.id == ticket_id).first()

    def get_tickets(
        self,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        customer_tier: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        assigned_team: Optional[str] = None,
    ) -> tuple[list[Ticket], int]:
        """Get paginated list of tickets with filters.

        Args:
            page: Page number (1-indexed).
            page_size: Number of tickets per page.
            category: Filter by category.
            customer_tier: Filter by customer tier.
            priority: Filter by priority.
            status: Filter by status.
            assigned_team: Filter by assigned team.

        Returns:
            Tuple of (list of tickets, total count).
        """
        query = self.db.query(Ticket)

        # Apply filters
        if category:
            query = query.filter(Ticket.category == category.lower())
        if customer_tier:
            query = query.filter(Ticket.customer_tier == customer_tier.lower())
        if priority:
            query = query.filter(Ticket.current_priority == priority.upper())
        if status:
            query = query.filter(Ticket.status == status.lower())
        if assigned_team:
            query = query.filter(Ticket.assigned_team == assigned_team)

        # Get total count
        total = query.count()

        # Apply pagination
        offset = (page - 1) * page_size
        tickets = query.order_by(Ticket.created_at.desc()).offset(offset).limit(page_size).all()

        return tickets, total

    def update_ticket(self, ticket_id: int, ticket_data: TicketUpdate) -> Optional[Ticket]:
        """Update an existing ticket.

        Args:
            ticket_id: Ticket ID.
            ticket_data: Ticket update data.

        Returns:
            Updated Ticket object or None if not found.
        """
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None

        update_data = ticket_data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(ticket, field, value)

        # Auto-calculate resolution time if being resolved
        if ticket_data.status in ["resolved", "closed"] and ticket_data.resolved_at:
            delta = ticket_data.resolved_at - ticket.created_at
            ticket.resolution_time_minutes = int(delta.total_seconds() / 60)

            # Check if SLA was breached
            if ticket.resolution_time_minutes > ticket.sla_target_minutes:
                ticket.breach_sla = True

        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def delete_ticket(self, ticket_id: int) -> bool:
        """Delete a ticket.

        Args:
            ticket_id: Ticket ID.

        Returns:
            True if deleted, False if not found.
        """
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return False

        self.db.delete(ticket)
        self.db.commit()
        return True

    def get_ticket_stats(self) -> dict:
        """Get ticket statistics.

        Returns:
            Dictionary of ticket statistics.
        """
        total = self.db.query(func.count(Ticket.id)).scalar()
        open_count = (
            self.db.query(func.count(Ticket.id)).filter(Ticket.status == "open").scalar()
        )
        breached = (
            self.db.query(func.count(Ticket.id)).filter(Ticket.breach_sla == True).scalar()
        )
        high_risk = (
            self.db.query(func.count(Ticket.id))
            .filter(Ticket.breach_probability >= 0.6)
            .scalar()
        )

        avg_breach_prob = self.db.query(func.avg(Ticket.breach_probability)).scalar()

        return {
            "total_tickets": total or 0,
            "open_tickets": open_count or 0,
            "breached_tickets": breached or 0,
            "high_risk_tickets": high_risk or 0,
            "avg_breach_probability": float(avg_breach_prob) if avg_breach_prob else None,
        }

    def get_tickets_by_category(self) -> list[dict]:
        """Get ticket counts by category.

        Returns:
            List of category counts.
        """
        results = (
            self.db.query(Ticket.category, func.count(Ticket.id).label("count"))
            .group_by(Ticket.category)
            .all()
        )
        return [{"category": r.category, "count": r.count} for r in results]

    def get_breach_risk_distribution(self) -> list[dict]:
        """Get distribution of breach risk probabilities.

        Returns:
            List of risk buckets with counts.
        """
        # Define risk buckets
        buckets = [
            ("Low (0-0.4)", 0.0, 0.4),
            ("Medium (0.4-0.6)", 0.4, 0.6),
            ("High (0.6-0.8)", 0.6, 0.8),
            ("Critical (0.8-1.0)", 0.8, 1.0),
        ]

        distribution = []
        for label, low, high in buckets:
            if high == 1.0:
                count = (
                    self.db.query(func.count(Ticket.id))
                    .filter(
                        and_(
                            Ticket.breach_probability >= low,
                            Ticket.breach_probability <= high,
                        )
                    )
                    .scalar()
                )
            else:
                count = (
                    self.db.query(func.count(Ticket.id))
                    .filter(
                        and_(
                            Ticket.breach_probability >= low,
                            Ticket.breach_probability < high,
                        )
                    )
                    .scalar()
                )
            distribution.append({"bucket": label, "count": count or 0})

        return distribution
