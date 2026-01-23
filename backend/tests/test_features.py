"""Tests for feature generation service."""
from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.db.models import Ticket
from app.services.feature_service import FeatureService


class TestFeatureService:
    """Tests for FeatureService."""

    def test_compute_time_open_minutes_open_ticket(self, db: Session):
        """Test computing time open for an open ticket."""
        service = FeatureService(db)
        created_at = datetime.utcnow() - timedelta(hours=2)

        time_open = service.compute_time_open_minutes(created_at)

        # Should be approximately 120 minutes (allow some tolerance)
        assert 118 <= time_open <= 122

    def test_compute_time_open_minutes_resolved_ticket(self, db: Session):
        """Test computing time open for a resolved ticket."""
        service = FeatureService(db)
        created_at = datetime.utcnow() - timedelta(hours=3)
        resolved_at = datetime.utcnow() - timedelta(hours=1)

        time_open = service.compute_time_open_minutes(created_at, resolved_at)

        # Should be exactly 120 minutes (3 hours - 1 hour = 2 hours)
        assert time_open == 120

    def test_get_customer_history_no_history(self, db: Session):
        """Test getting customer history when no previous tickets exist."""
        service = FeatureService(db)

        history = service.get_customer_history("NEW_CUSTOMER")

        assert history.ticket_count_30d == 0
        assert history.last_breach_flag is False
        assert history.avg_resolution_time_minutes is None

    def test_get_customer_history_with_tickets(self, db: Session):
        """Test getting customer history with previous tickets."""
        service = FeatureService(db)
        customer_id = "CUST_HISTORY"

        # Create some historical tickets
        for i in range(3):
            ticket = Ticket(
                customer_id=customer_id,
                category="technical",
                customer_tier="gold",
                text="Historical ticket",
                status="resolved",
                breach_sla=(i == 0),  # First ticket breached
                resolution_time_minutes=60 + (i * 30),
                created_at=datetime.utcnow() - timedelta(days=i * 5),
            )
            db.add(ticket)
        db.commit()

        history = service.get_customer_history(customer_id)

        assert history.ticket_count_30d == 3
        assert history.last_breach_flag is True  # Most recent ticket breached
        assert history.avg_resolution_time_minutes == 90  # (60 + 90 + 120) / 3

    def test_get_customer_history_excludes_ticket(self, db: Session):
        """Test that customer history excludes specified ticket."""
        service = FeatureService(db)
        customer_id = "CUST_EXCLUDE"

        # Create tickets
        tickets = []
        for i in range(3):
            ticket = Ticket(
                customer_id=customer_id,
                category="technical",
                customer_tier="gold",
                text="Ticket",
                status="open",
                created_at=datetime.utcnow() - timedelta(days=i),
            )
            db.add(ticket)
            tickets.append(ticket)
        db.commit()

        for ticket in tickets:
            db.refresh(ticket)

        # Exclude the first ticket
        history = service.get_customer_history(customer_id, exclude_ticket_id=tickets[0].id)

        assert history.ticket_count_30d == 2

    def test_prepare_features_for_prediction(self, db: Session):
        """Test preparing features for prediction."""
        service = FeatureService(db)

        features = service.prepare_features_for_prediction(
            customer_id="NEW_CUST",
            category="technical",
            customer_tier="gold",
            text="Test ticket description",
        )

        assert features["category"] == "technical"
        assert features["customer_tier"] == "gold"
        assert features["text"] == "Test ticket description"
        assert features["time_open_minutes"] >= 0
        assert features["ticket_count_30d"] == 0
        assert features["last_breach_flag"] == 0
        assert features["avg_resolution_time_minutes"] == 0.0

    def test_get_tier_sla_multiplier(self, db: Session):
        """Test SLA multiplier by tier."""
        service = FeatureService(db)

        assert service.get_tier_sla_multiplier("platinum") == 0.5
        assert service.get_tier_sla_multiplier("gold") == 0.75
        assert service.get_tier_sla_multiplier("silver") == 1.0
        assert service.get_tier_sla_multiplier("bronze") == 1.5
        assert service.get_tier_sla_multiplier("unknown") == 1.0

    def test_get_category_base_priority(self, db: Session):
        """Test base priority by category."""
        service = FeatureService(db)

        assert service.get_category_base_priority("security") == "P1"
        assert service.get_category_base_priority("bug") == "P2"
        assert service.get_category_base_priority("technical") == "P2"
        assert service.get_category_base_priority("billing") == "P3"
        assert service.get_category_base_priority("feature_request") == "P4"
        assert service.get_category_base_priority("unknown") == "P3"
