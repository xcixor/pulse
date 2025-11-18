"""Tests for Phase 4 enhanced API endpoints."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import models
from datetime import datetime, UTC

client = TestClient(app)


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_counties():
    """Test counties endpoint."""
    response = client.get("/api/v1/counties")
    assert response.status_code == 200
    data = response.json()
    assert "counties" in data
    # Should have counties from seed data
    assert len(data["counties"]) > 0


def test_get_topics():
    """Test topics endpoint."""
    response = client.get("/api/v1/topics")
    assert response.status_code == 200
    data = response.json()
    assert "topics" in data


def test_get_trends():
    """Test trends endpoint."""
    response = client.get("/api/v1/trends?days=7&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "trends" in data
    assert "period_start" in data
    assert "period_end" in data


def test_get_alarms():
    """Test alarms endpoint."""
    response = client.get("/api/v1/alarms")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


def test_get_reports():
    """Test reports endpoint."""
    response = client.get("/api/v1/reports")
    assert response.status_code == 200
    data = response.json()
    assert "reports" in data


def test_create_alarm_rule():
    """Test creating an alarm rule."""
    payload = {
        "name": "Test Stockout Alert",
        "description": "Test alert for stockouts",
        "expression": {
            "sentiment": "negative",
            "keywords": ["stockout", "no pads"]
        },
        "severity": "high",
        "enabled": True
    }
    response = client.post("/api/v1/alarm_rules", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["severity"] == "high"
    assert "id" in data
    return data["id"]


def test_list_alarm_rules():
    """Test listing alarm rules."""
    # Create a rule first
    test_create_alarm_rule()

    response = client.get("/api/v1/alarm_rules")
    assert response.status_code == 200
    data = response.json()
    assert "alarm_rules" in data
    assert len(data["alarm_rules"]) > 0


def test_update_alarm_rule():
    """Test updating an alarm rule."""
    # Create a rule first
    rule_id = test_create_alarm_rule()

    update_payload = {
        "name": "Updated Stockout Alert",
        "enabled": False
    }
    response = client.put(f"/api/v1/alarm_rules/{rule_id}", json=update_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Stockout Alert"
    assert data["enabled"] is False


def test_get_alarm_rule():
    """Test getting a single alarm rule."""
    rule_id = test_create_alarm_rule()

    response = client.get(f"/api/v1/alarm_rules/{rule_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == rule_id


def test_delete_alarm_rule():
    """Test deleting an alarm rule."""
    rule_id = test_create_alarm_rule()

    response = client.delete(f"/api/v1/alarm_rules/{rule_id}")
    assert response.status_code == 200

    # Verify it's deleted
    response = client.get(f"/api/v1/alarm_rules/{rule_id}")
    assert response.status_code == 404


def test_create_post():
    """Test creating a post."""
    payload = {
        "platform": "twitter",
        "platform_post_id": "test_123",
        "raw_text": "This is a test post about menstrual health",
        "created_at_platform": datetime.now(UTC).isoformat(),
        "sentiment": "neutral"
    }
    response = client.post("/api/v1/posts", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["platform"] == "twitter"
    assert "id" in data


def test_get_post():
    """Test getting a single post."""
    # Create a post first
    payload = {
        "platform": "twitter",
        "platform_post_id": "test_456",
        "raw_text": "Another test post",
        "created_at_platform": datetime.now(UTC).isoformat(),
    }
    create_response = client.post("/api/v1/posts", json=payload)
    post_id = create_response.json()["id"]

    # Get the post
    response = client.get(f"/api/v1/posts/{post_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == post_id


def test_get_sentiment_data():
    """Test getting sentiment data (posts)."""
    response = client.get("/api/v1/sentiment_data?limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


def test_get_sentiment_by_location():
    """Test sentiment breakdown by location."""
    response = client.get("/api/v1/sentiment_by_location/MOM3")
    assert response.status_code == 200
    data = response.json()
    assert "location" in data
    assert "positive" in data
    assert "negative" in data
    assert "neutral" in data
