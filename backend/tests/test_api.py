"""Tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Ticket, TeamCapacity


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_check(self, client: TestClient):
        """Test health check returns healthy status."""
        response = client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert data["database"] == "connected"


class TestTicketEndpoints:
    """Tests for ticket CRUD endpoints."""

    def test_create_ticket(
        self, client: TestClient, auth_headers: dict, sample_ticket_data: dict
    ):
        """Test creating a ticket."""
        response = client.post(
            "/api/v1/tickets",
            json=sample_ticket_data,
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["customer_id"] == sample_ticket_data["customer_id"]
        assert data["category"] == sample_ticket_data["category"]
        assert data["status"] == "open"
        assert "id" in data

    def test_create_ticket_without_auth(
        self, client: TestClient, sample_ticket_data: dict
    ):
        """Test creating a ticket without authentication fails."""
        response = client.post("/api/v1/tickets", json=sample_ticket_data)

        assert response.status_code == 401

    def test_create_ticket_invalid_category(
        self, client: TestClient, auth_headers: dict, sample_ticket_data: dict
    ):
        """Test creating a ticket with invalid category fails."""
        sample_ticket_data["category"] = "invalid_category"

        response = client.post(
            "/api/v1/tickets",
            json=sample_ticket_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    def test_create_ticket_invalid_tier(
        self, client: TestClient, auth_headers: dict, sample_ticket_data: dict
    ):
        """Test creating a ticket with invalid tier fails."""
        sample_ticket_data["customer_tier"] = "diamond"

        response = client.post(
            "/api/v1/tickets",
            json=sample_ticket_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    def test_list_tickets(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test listing tickets."""
        response = client.get("/api/v1/tickets", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "tickets" in data
        assert data["total"] == 10
        assert len(data["tickets"]) == 10

    def test_list_tickets_pagination(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test ticket list pagination."""
        response = client.get(
            "/api/v1/tickets?page=1&page_size=5",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["tickets"]) == 5
        assert data["page"] == 1
        assert data["page_size"] == 5
        assert data["total_pages"] == 2

    def test_list_tickets_filter_by_category(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test filtering tickets by category."""
        response = client.get(
            "/api/v1/tickets?category=technical",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        for ticket in data["tickets"]:
            assert ticket["category"] == "technical"

    def test_list_tickets_filter_by_status(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test filtering tickets by status."""
        response = client.get(
            "/api/v1/tickets?status=open",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10  # All sample tickets are open

    def test_get_ticket(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test getting a specific ticket."""
        ticket_id = sample_tickets[0].id

        response = client.get(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == ticket_id
        assert "customer_history" in data

    def test_get_ticket_not_found(self, client: TestClient, auth_headers: dict):
        """Test getting a non-existent ticket."""
        response = client.get("/api/v1/tickets/99999", headers=auth_headers)

        assert response.status_code == 404

    def test_update_ticket(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test updating a ticket."""
        ticket_id = sample_tickets[0].id

        response = client.patch(
            f"/api/v1/tickets/{ticket_id}",
            json={"status": "in_progress", "current_priority": "P1"},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["current_priority"] == "P1"

    def test_delete_ticket(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test deleting a ticket."""
        ticket_id = sample_tickets[0].id

        response = client.delete(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_headers,
        )

        assert response.status_code == 204

        # Verify it's deleted
        response = client.get(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestTeamEndpoints:
    """Tests for team capacity endpoints."""

    def test_list_teams(
        self, client: TestClient, auth_headers: dict, sample_teams: list
    ):
        """Test listing teams."""
        response = client.get("/api/v1/teams", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5

    def test_create_team(self, client: TestClient, auth_headers: dict):
        """Test creating a team."""
        response = client.post(
            "/api/v1/teams",
            json={
                "team_name": "new_team",
                "max_capacity": 40,
                "open_ticket_count": 5,
            },
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["team_name"] == "new_team"
        assert data["max_capacity"] == 40
        assert data["open_ticket_count"] == 5

    def test_create_duplicate_team(
        self, client: TestClient, auth_headers: dict, sample_teams: list
    ):
        """Test creating a duplicate team fails."""
        response = client.post(
            "/api/v1/teams",
            json={
                "team_name": "tier1_support",
                "max_capacity": 40,
            },
            headers=auth_headers,
        )

        assert response.status_code == 409

    def test_update_team(
        self, client: TestClient, auth_headers: dict, sample_teams: list
    ):
        """Test updating team capacity."""
        response = client.patch(
            "/api/v1/teams/tier1_support",
            json={"max_capacity": 60, "open_ticket_count": 30},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["max_capacity"] == 60
        assert data["open_ticket_count"] == 30


class TestAnalyticsEndpoints:
    """Tests for analytics endpoints."""

    def test_get_categories_analytics(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test getting category analytics."""
        response = client.get("/api/v1/analytics/categories", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Check that each category has count
        for item in data:
            assert "category" in item
            assert "count" in item

    def test_get_breach_risk_analytics(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test getting breach risk distribution."""
        response = client.get("/api/v1/analytics/breach-risk", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 4  # 4 risk buckets

    def test_get_stats(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test getting overall stats."""
        response = client.get("/api/v1/analytics/stats", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["total_tickets"] == 10
        assert "open_tickets" in data
        assert "breached_tickets" in data


class TestMetricsEndpoint:
    """Tests for /metrics endpoint."""

    def test_get_metrics(
        self, client: TestClient, auth_headers: dict, sample_tickets: list
    ):
        """Test getting system metrics."""
        response = client.get("/api/v1/metrics", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "total_predictions" in data
        assert "total_tickets" in data
        assert "uptime_seconds" in data
        assert data["total_tickets"] == 10

    def test_metrics_requires_auth(self, client: TestClient):
        """Test metrics endpoint requires authentication."""
        response = client.get("/api/v1/metrics")

        assert response.status_code == 401


class TestPredictEndpoint:
    """Tests for /predict endpoint."""

    def test_predict_without_models(
        self, client: TestClient, auth_headers: dict, sample_ticket_data: dict
    ):
        """Test prediction fails gracefully without trained models."""
        response = client.post(
            "/api/v1/predict",
            json={
                "customer_id": sample_ticket_data["customer_id"],
                "category": sample_ticket_data["category"],
                "customer_tier": sample_ticket_data["customer_tier"],
                "text": sample_ticket_data["text"],
            },
            headers=auth_headers,
        )

        # Should return 503 if models aren't loaded
        assert response.status_code == 503

    def test_predict_requires_auth(self, client: TestClient):
        """Test prediction endpoint requires authentication."""
        response = client.post(
            "/api/v1/predict",
            json={
                "customer_id": "test",
                "category": "technical",
                "customer_tier": "gold",
                "text": "Test ticket",
            },
        )

        assert response.status_code == 401

    def test_predict_validation(self, client: TestClient, auth_headers: dict):
        """Test prediction request validation."""
        response = client.post(
            "/api/v1/predict",
            json={
                "customer_id": "",  # Empty customer ID
                "category": "technical",
                "customer_tier": "gold",
                "text": "Test ticket",
            },
            headers=auth_headers,
        )

        assert response.status_code == 422
