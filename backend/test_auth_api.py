import pytest
import jwt

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database.db import Base, get_db
from app.main import app
from app.models import User
from app.security.password import hash_password, verify_password


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture
def auth_api_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_test_token(payload):
    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def test_register_user(auth_api_setup):

    client = auth_api_setup["client"]
    db = auth_api_setup["db"]

    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["username"] == "testuser"
    assert data["email"] == "testuser@example.com"
    assert data["is_active"] is True

    assert "hashed_password" not in data
    assert "password" not in data

    user = db.query(User).filter(
        User.email == "testuser@example.com"
    ).first()

    assert user is not None
    assert user.hashed_password != "password123"
    assert verify_password(
        "password123",
        user.hashed_password,
    )


def test_register_duplicate_email(auth_api_setup):

    client = auth_api_setup["client"]

    client.post(
        "/auth/register",
        json={
            "username": "firstuser",
            "email": "same@example.com",
            "password": "password123",
        },
    )

    response = client.post(
        "/auth/register",
        json={
            "username": "seconduser",
            "email": "same@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 409


def test_register_duplicate_username(auth_api_setup):

    client = auth_api_setup["client"]

    client.post(
        "/auth/register",
        json={
            "username": "sameuser",
            "email": "first@example.com",
            "password": "password123",
        },
    )

    response = client.post(
        "/auth/register",
        json={
            "username": "sameuser",
            "email": "second@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 409


def test_register_invalid_data(auth_api_setup):

    client = auth_api_setup["client"]

    response = client.post(
        "/auth/register",
        json={
            "username": "ab",
            "email": "invalid-email",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_login_success(auth_api_setup):

    client = auth_api_setup["client"]

    client.post(
        "/auth/register",
        json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "password123",
        },
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "login@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials(auth_api_setup):

    client = auth_api_setup["client"]

    response = client.post(
        "/auth/login",
        data={
            "username": "unknown@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


def test_login_inactive_user(auth_api_setup):

    client = auth_api_setup["client"]
    db = auth_api_setup["db"]

    user = User(
        username="inactiveuser",
        email="inactive@example.com",
        hashed_password=hash_password("password123"),
        is_active=False,
    )

    db.add(user)
    db.commit()

    response = client.post(
        "/auth/login",
        data={
            "username": "inactive@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 403


def test_get_current_user(auth_api_setup):

    client = auth_api_setup["client"]

    client.post(
        "/auth/register",
        json={
            "username": "profileuser",
            "email": "profile@example.com",
            "password": "password123",
        },
    )

    login_response = client.post(
        "/auth/login",
        data={
            "username": "profile@example.com",
            "password": "password123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == "profileuser"
    assert data["email"] == "profile@example.com"


def test_get_current_user_without_token(auth_api_setup):

    client = auth_api_setup["client"]

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_get_current_user_with_invalid_token(auth_api_setup):

    client = auth_api_setup["client"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value",
        },
    )

    assert response.status_code == 401


def test_token_with_non_numeric_subject(auth_api_setup):

    client = auth_api_setup["client"]

    token = create_test_token({
        "sub": "not-a-user-id",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    })

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_token_with_numeric_subject_as_integer(auth_api_setup):

    client = auth_api_setup["client"]

    token = create_test_token({
        "sub": 123,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    })

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_token_without_expiration(auth_api_setup):

    client = auth_api_setup["client"]

    token = create_test_token({
        "sub": "1",
    })

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_expired_token(auth_api_setup):

    client = auth_api_setup["client"]

    token = create_test_token({
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
    })

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_token_with_unknown_user(auth_api_setup):

    client = auth_api_setup["client"]

    token = create_test_token({
        "sub": "999999",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    })

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_token_signed_with_wrong_secret(auth_api_setup):

    client = auth_api_setup["client"]

    wrong_secret = "incorrect-test-secret-key-at-least-32-bytes"

    token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        wrong_secret,
        algorithm=settings.ALGORITHM,
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401