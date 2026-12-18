"""HTTP integration tests for authenticated collaboration requests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


PASSWORD = "StanConnectTest123!"


@pytest.fixture
def client():
    """Create an isolated test database and HTTP client."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    test_client = TestClient(app)

    yield test_client

    test_client.close()
    app.dependency_overrides.clear()
    app.dependency_overrides.update(original_overrides)
    engine.dispose()


def register_user(client, email):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201, response.text

    csrf_token = client.cookies.get("stan_csrf")
    assert csrf_token

    return csrf_token


def create_creator_profile(client, email):
    csrf_token = register_user(client, email)

    response = client.post(
        "/api/creators/me",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "name": "Test Creator",
            "username": email.split("@")[0],
            "city": "Gurugram",
            "locality": "Sector 14",
            "niche": "Technology",
            "platform": "Instagram",
            "follower_count": 500,
            "bio": "A fictional test creator.",
            "collaboration_goals": "Find collaboration partners.",
            "availability": "Weekends",
            "content_style": "Educational",
        },
    )

    assert response.status_code == 201, response.text

    return response.json()["id"], csrf_token


def send_request(client, sender_id, recipient_id, csrf_token):
    return client.post(
        f"/api/creators/{sender_id}/collaboration-requests",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "recipient_id": recipient_id,
            "message": "Would you like to collaborate?",
        },
    )


def test_unauthenticated_user_cannot_create_request(client):
    response = client.post(
        "/api/creators/1/collaboration-requests",
        json={
            "recipient_id": 2,
            "message": "Let's collaborate.",
        },
    )

    assert response.status_code == 401


def test_user_without_creator_profile_cannot_create_request(client):
    register_user(client, "unlinked@example.com")

    response = client.post(
        "/api/creators/1/collaboration-requests",
        headers={
            "X-CSRF-Token": client.cookies.get("stan_csrf"),
        },
        json={
            "recipient_id": 2,
            "message": "Let's collaborate.",
        },
    )

    assert response.status_code == 403


def test_missing_csrf_token_is_rejected(client):
    sender_id, _ = create_creator_profile(
        client,
        "sender@example.com",
    )

    response = client.post(
        f"/api/creators/{sender_id}/collaboration-requests",
        json={
            "recipient_id": sender_id + 1,
            "message": "Let's collaborate.",
        },
    )

    assert response.status_code == 403


def test_creator_cannot_spoof_sender_id(client):
    actual_sender_id, csrf_token = create_creator_profile(
        client,
        "actualsender@example.com",
    )

    response = client.post(
        f"/api/creators/{actual_sender_id + 100}/collaboration-requests",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "recipient_id": actual_sender_id + 1,
            "message": "Let's collaborate.",
        },
    )

    assert response.status_code == 403


def test_authenticated_creator_can_create_request(client):
    sender_id, csrf_token = create_creator_profile(
        client,
        "sender@example.com",
    )

    # Create a second account using a separate client session.
    recipient_client = TestClient(app)
    recipient_id, _ = create_creator_profile(
        recipient_client,
        "recipient@example.com",
    )

    response = send_request(
        client,
        sender_id,
        recipient_id,
        csrf_token,
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["sender"]["id"] == sender_id
    assert data["recipient"]["id"] == recipient_id
    assert data["status"] == "pending"
    assert data["message"] == "Would you like to collaborate?"

    recipient_client.close()


def test_only_recipient_can_accept_request(client):
    sender_id, sender_csrf = create_creator_profile(
        client,
        "sender@example.com",
    )

    recipient_client = TestClient(app)
    recipient_id, recipient_csrf = create_creator_profile(
        recipient_client,
        "recipient@example.com",
    )

    request_response = send_request(
        client,
        sender_id,
        recipient_id,
        sender_csrf,
    )

    assert request_response.status_code == 201

    request_id = request_response.json()["id"]

    # Sender must not be allowed to accept their own request.
    sender_response = client.post(
        f"/api/creators/{sender_id}/collaboration-requests/{request_id}/accept",
        headers={"X-CSRF-Token": sender_csrf},
    )

    assert sender_response.status_code == 403

    # The intended recipient can accept it.
    recipient_response = recipient_client.post(
        f"/api/creators/{recipient_id}/collaboration-requests/{request_id}/accept",
        headers={"X-CSRF-Token": recipient_csrf},
    )

    assert recipient_response.status_code == 200
    assert recipient_response.json()["status"] == "accepted"

    recipient_client.close()


def test_only_recipient_can_reject_request(client):
    sender_id, sender_csrf = create_creator_profile(
        client,
        "sender@example.com",
    )

    recipient_client = TestClient(app)
    recipient_id, recipient_csrf = create_creator_profile(
        recipient_client,
        "recipient@example.com",
    )

    request_response = send_request(
        client,
        sender_id,
        recipient_id,
        sender_csrf,
    )

    assert request_response.status_code == 201

    request_id = request_response.json()["id"]

    response = recipient_client.post(
        f"/api/creators/{recipient_id}/collaboration-requests/{request_id}/reject",
        headers={"X-CSRF-Token": recipient_csrf},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

    recipient_client.close()


def test_duplicate_pending_request_is_rejected(client):
    sender_id, sender_csrf = create_creator_profile(
        client,
        "sender@example.com",
    )

    recipient_client = TestClient(app)
    recipient_id, _ = create_creator_profile(
        recipient_client,
        "recipient@example.com",
    )

    first_response = send_request(
        client,
        sender_id,
        recipient_id,
        sender_csrf,
    )

    assert first_response.status_code == 201

    second_response = send_request(
        client,
        sender_id,
        recipient_id,
        sender_csrf,
    )

    assert second_response.status_code == 409

    recipient_client.close()

def test_unauthenticated_user_cannot_fetch_creator_matches(client):
    response = client.get("/api/creators/1/matches")
    assert response.status_code == 401


def test_creator_can_only_fetch_own_matches(client):
    creator_id, _csrf = create_creator_profile(
        client,
        "matchowner@example.com",
    )

    own_response = client.get(f"/api/creators/{creator_id}/matches")
    assert own_response.status_code == 200
    assert own_response.json() == []

    other_response = client.get(f"/api/creators/{creator_id + 100}/matches")
    assert other_response.status_code == 403

