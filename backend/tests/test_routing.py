"""Tests for routing and workload balancing service."""
import pytest
from sqlalchemy.orm import Session

from app.db.models import TeamCapacity
from app.services.routing_service import RoutingService


class TestRoutingService:
    """Tests for RoutingService."""

    def test_get_primary_team_for_category(self, db: Session):
        """Test getting primary team for different categories."""
        service = RoutingService(db)

        assert service.get_primary_team_for_category("technical") == "tier1_support"
        assert service.get_primary_team_for_category("billing") == "billing"
        assert service.get_primary_team_for_category("security") == "security"
        assert service.get_primary_team_for_category("bug") == "engineering"
        assert service.get_primary_team_for_category("feature_request") == "engineering"
        assert service.get_primary_team_for_category("integration") == "tier2_support"

    def test_is_team_available_no_capacity_record(self, db: Session):
        """Test team availability when no capacity record exists."""
        service = RoutingService(db)

        # Team without capacity record should be available
        assert service.is_team_available("nonexistent_team") is True

    def test_is_team_available_under_capacity(self, db: Session, sample_teams: list):
        """Test team availability when under capacity."""
        service = RoutingService(db)

        # tier1_support has 20/50 (under capacity)
        assert service.is_team_available("tier1_support") is True

    def test_is_team_available_at_capacity(self, db: Session):
        """Test team availability when at capacity."""
        service = RoutingService(db)

        # Create a team at capacity
        team = TeamCapacity(
            team_name="full_team",
            open_ticket_count=50,
            max_capacity=50,
        )
        db.add(team)
        db.commit()

        assert service.is_team_available("full_team") is False

    def test_is_team_available_over_capacity(self, db: Session):
        """Test team availability when over capacity."""
        service = RoutingService(db)

        # Create a team over capacity
        team = TeamCapacity(
            team_name="overloaded_team",
            open_ticket_count=60,
            max_capacity=50,
        )
        db.add(team)
        db.commit()

        assert service.is_team_available("overloaded_team") is False

    def test_recommend_team_primary_available(self, db: Session, sample_teams: list):
        """Test team recommendation when primary team is available."""
        service = RoutingService(db)

        # tier1_support handles technical and has capacity
        recommended = service.recommend_team("technical")
        assert recommended == "tier1_support"

    def test_recommend_team_fallback_to_second(self, db: Session):
        """Test team recommendation falls back when primary is over capacity."""
        service = RoutingService(db)

        # Create teams with tier1 over capacity
        team1 = TeamCapacity(
            team_name="tier1_support",
            open_ticket_count=50,
            max_capacity=50,
        )
        team2 = TeamCapacity(
            team_name="tier2_support",
            open_ticket_count=10,
            max_capacity=30,
        )
        db.add(team1)
        db.add(team2)
        db.commit()

        recommended = service.recommend_team("technical")
        assert recommended == "tier2_support"

    def test_recommend_team_all_over_capacity(self, db: Session):
        """Test team recommendation when all teams are over capacity."""
        service = RoutingService(db)

        # Create all teams over capacity
        teams = [
            TeamCapacity(team_name="tier1_support", open_ticket_count=50, max_capacity=50),
            TeamCapacity(team_name="tier2_support", open_ticket_count=30, max_capacity=30),
            TeamCapacity(team_name="engineering", open_ticket_count=25, max_capacity=25),
        ]
        for team in teams:
            db.add(team)
        db.commit()

        # Should still return primary team even if over capacity
        recommended = service.recommend_team("technical")
        assert recommended == "tier1_support"

    def test_recommend_priority_p1(self, db: Session):
        """Test P1 priority recommendation."""
        service = RoutingService(db)

        # >= 0.80 should be P1
        assert service.recommend_priority(0.80, 0.50) == "P1"
        assert service.recommend_priority(0.50, 0.80) == "P1"
        assert service.recommend_priority(0.90, 0.90) == "P1"

    def test_recommend_priority_p2(self, db: Session):
        """Test P2 priority recommendation."""
        service = RoutingService(db)

        # >= 0.60 and < 0.80 should be P2
        assert service.recommend_priority(0.60, 0.50) == "P2"
        assert service.recommend_priority(0.50, 0.60) == "P2"
        assert service.recommend_priority(0.79, 0.79) == "P2"

    def test_recommend_priority_p3(self, db: Session):
        """Test P3 priority recommendation."""
        service = RoutingService(db)

        # >= 0.40 and < 0.60 should be P3
        assert service.recommend_priority(0.40, 0.30) == "P3"
        assert service.recommend_priority(0.30, 0.40) == "P3"
        assert service.recommend_priority(0.59, 0.59) == "P3"

    def test_recommend_priority_p4(self, db: Session):
        """Test P4 priority recommendation."""
        service = RoutingService(db)

        # < 0.40 should be P4
        assert service.recommend_priority(0.20, 0.30) == "P4"
        assert service.recommend_priority(0.10, 0.10) == "P4"
        assert service.recommend_priority(0.39, 0.39) == "P4"

    def test_increment_team_count_existing(self, db: Session, sample_teams: list):
        """Test incrementing ticket count for existing team."""
        service = RoutingService(db)

        initial_count = sample_teams[0].open_ticket_count

        service.increment_team_count("tier1_support")

        db.refresh(sample_teams[0])
        assert sample_teams[0].open_ticket_count == initial_count + 1

    def test_increment_team_count_new_team(self, db: Session):
        """Test incrementing ticket count creates new team if not exists."""
        service = RoutingService(db)

        service.increment_team_count("new_team")

        team = service.get_team_capacity("new_team")
        assert team is not None
        assert team.open_ticket_count == 1

    def test_decrement_team_count(self, db: Session, sample_teams: list):
        """Test decrementing ticket count."""
        service = RoutingService(db)

        initial_count = sample_teams[0].open_ticket_count

        service.decrement_team_count("tier1_support")

        db.refresh(sample_teams[0])
        assert sample_teams[0].open_ticket_count == initial_count - 1

    def test_decrement_team_count_at_zero(self, db: Session):
        """Test decrementing doesn't go below zero."""
        service = RoutingService(db)

        team = TeamCapacity(
            team_name="empty_team",
            open_ticket_count=0,
            max_capacity=50,
        )
        db.add(team)
        db.commit()

        service.decrement_team_count("empty_team")

        db.refresh(team)
        assert team.open_ticket_count == 0

    def test_initialize_default_teams(self, db: Session):
        """Test initializing default teams."""
        service = RoutingService(db)

        service.initialize_default_teams()

        teams = service.get_all_team_capacities()
        team_names = [t.team_name for t in teams]

        assert "tier1_support" in team_names
        assert "tier2_support" in team_names
        assert "engineering" in team_names
        assert "billing" in team_names
        assert "security" in team_names

    def test_get_fallback_teams(self, db: Session):
        """Test getting fallback teams."""
        service = RoutingService(db)

        fallbacks = service.get_fallback_teams("tier1_support")
        assert "tier2_support" in fallbacks
        assert "engineering" in fallbacks

        fallbacks = service.get_fallback_teams("security")
        assert "engineering" in fallbacks
