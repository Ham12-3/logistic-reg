"""Pytest fixtures for SLA Guard tests."""
import os
import pytest
from datetime import datetime, timedelta
from typing import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base
from app.db.models import Ticket, TeamCapacity
from app.main import app
from app.db import get_db


# Test database
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """Create a fresh database session for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """Create a test client with database override."""
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    os.environ["API_KEY"] = "test-api-key"

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def api_key() -> str:
    """Get the test API key."""
    return "test-api-key"


@pytest.fixture
def auth_headers(api_key: str) -> dict:
    """Get authentication headers."""
    return {"X-API-Key": api_key}


@pytest.fixture
def sample_ticket_data() -> dict:
    """Get sample ticket data for testing."""
    return {
        "customer_id": "CUST_00001",
        "category": "technical",
        "customer_tier": "gold",
        "text": "Unable to connect to the API endpoint. Getting timeout errors.",
        "status": "open",
        "current_priority": "P3",
        "sla_target_minutes": 240,
    }


@pytest.fixture
def sample_tickets(db: Session) -> list[Ticket]:
    """Create sample tickets in the database."""
    tickets = []
    categories = ["technical", "billing", "security", "bug"]
    tiers = ["bronze", "silver", "gold", "platinum"]

    for i in range(10):
        ticket = Ticket(
            customer_id=f"CUST_{i:05d}",
            category=categories[i % 4],
            customer_tier=tiers[i % 4],
            text=f"Test ticket {i} with some description text.",
            status="open",
            current_priority=f"P{(i % 4) + 1}",
            sla_target_minutes=240,
            created_at=datetime.utcnow() - timedelta(hours=i),
        )
        db.add(ticket)
        tickets.append(ticket)

    db.commit()

    for ticket in tickets:
        db.refresh(ticket)

    return tickets


@pytest.fixture
def sample_teams(db: Session) -> list[TeamCapacity]:
    """Create sample team capacity records."""
    teams = [
        TeamCapacity(team_name="tier1_support", open_ticket_count=20, max_capacity=50),
        TeamCapacity(team_name="tier2_support", open_ticket_count=25, max_capacity=30),
        TeamCapacity(team_name="engineering", open_ticket_count=10, max_capacity=25),
        TeamCapacity(team_name="billing", open_ticket_count=5, max_capacity=20),
        TeamCapacity(team_name="security", open_ticket_count=3, max_capacity=15),
    ]

    for team in teams:
        db.add(team)

    db.commit()

    for team in teams:
        db.refresh(team)

    return teams
