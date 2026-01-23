"""Routing and workload balancing service."""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import TeamCapacity


class RoutingService:
    """Service for ticket routing and workload balancing."""

    def __init__(self, db: Session):
        """Initialize the routing service.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def get_team_capacity(self, team_name: str) -> Optional[TeamCapacity]:
        """Get team capacity by name.

        Args:
            team_name: Name of the team.

        Returns:
            TeamCapacity object or None if not found.
        """
        return self.db.query(TeamCapacity).filter(TeamCapacity.team_name == team_name).first()

    def get_all_team_capacities(self) -> list[TeamCapacity]:
        """Get all team capacities.

        Returns:
            List of all TeamCapacity objects.
        """
        return self.db.query(TeamCapacity).all()

    def is_team_available(self, team_name: str) -> bool:
        """Check if a team has capacity.

        Args:
            team_name: Name of the team.

        Returns:
            True if team is under capacity, False otherwise.
        """
        capacity = self.get_team_capacity(team_name)
        if capacity is None:
            # Team doesn't exist in capacity table, assume available
            return True
        return not capacity.is_over_capacity

    def get_primary_team_for_category(self, category: str) -> str:
        """Get the primary team for a category.

        Args:
            category: Ticket category.

        Returns:
            Primary team name for the category.
        """
        return settings.category_team_mapping.get(category.lower(), "tier1_support")

    def get_fallback_teams(self, team_name: str) -> list[str]:
        """Get fallback teams for a given team.

        Args:
            team_name: Name of the team.

        Returns:
            List of fallback team names.
        """
        return settings.team_fallback_order.get(team_name, ["tier1_support"])

    def recommend_team(self, category: str) -> str:
        """Recommend a team based on category and workload.

        Uses category mapping first, then falls back to other teams
        if primary team is over capacity.

        Args:
            category: Ticket category.

        Returns:
            Recommended team name.
        """
        primary_team = self.get_primary_team_for_category(category)

        # Check if primary team is available
        if self.is_team_available(primary_team):
            return primary_team

        # Try fallback teams
        fallback_teams = self.get_fallback_teams(primary_team)
        for fallback_team in fallback_teams:
            if self.is_team_available(fallback_team):
                return fallback_team

        # If all teams are over capacity, return primary team anyway
        return primary_team

    def recommend_priority(
        self,
        breach_probability: float,
        escalation_probability: float,
    ) -> str:
        """Recommend priority based on prediction probabilities.

        Priority rules:
        - P1 if breach_probability >= 0.80 or escalation_probability >= 0.80
        - P2 if >= 0.60
        - P3 if >= 0.40
        - else P4

        Args:
            breach_probability: Probability of SLA breach.
            escalation_probability: Probability of escalation needed.

        Returns:
            Recommended priority (P1-P4).
        """
        max_prob = max(breach_probability, escalation_probability)

        if max_prob >= 0.80:
            return "P1"
        elif max_prob >= 0.60:
            return "P2"
        elif max_prob >= 0.40:
            return "P3"
        else:
            return "P4"

    def increment_team_count(self, team_name: str) -> None:
        """Increment open ticket count for a team.

        Args:
            team_name: Name of the team.
        """
        capacity = self.get_team_capacity(team_name)
        if capacity:
            capacity.open_ticket_count += 1
            self.db.commit()
        else:
            # Create new capacity record
            new_capacity = TeamCapacity(
                team_name=team_name,
                open_ticket_count=1,
                max_capacity=50,  # Default capacity
            )
            self.db.add(new_capacity)
            self.db.commit()

    def decrement_team_count(self, team_name: str) -> None:
        """Decrement open ticket count for a team.

        Args:
            team_name: Name of the team.
        """
        capacity = self.get_team_capacity(team_name)
        if capacity and capacity.open_ticket_count > 0:
            capacity.open_ticket_count -= 1
            self.db.commit()

    def initialize_default_teams(self) -> None:
        """Initialize default team capacities if they don't exist."""
        default_capacities = {
            "tier1_support": 50,
            "tier2_support": 30,
            "engineering": 25,
            "billing": 20,
            "security": 15,
        }

        for team_name, max_capacity in default_capacities.items():
            existing = self.get_team_capacity(team_name)
            if not existing:
                new_capacity = TeamCapacity(
                    team_name=team_name,
                    open_ticket_count=0,
                    max_capacity=max_capacity,
                )
                self.db.add(new_capacity)

        self.db.commit()
