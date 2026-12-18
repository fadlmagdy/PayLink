from fastapi.testclient import TestClient

from app.accounts.models import Wallet
from app.accounts.routes import get_db
from app.accounts.schemas import UserCreate
from app.accounts.service import create_user, pwd_context
from app.main import app


def test_create_user_successfully(db):
    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        phone="01012345678",
        password="password123",
    )

    user = create_user(db, user_data)

    assert user is not None
    assert user.full_name == "Test User"
    assert user.email == "test@example.com"
    assert user.phone == "01012345678"
    assert user.password_hash != "password123"

    assert pwd_context.verify("password123", user.password_hash)


def test_create_user_creates_wallet(db):
    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        phone="01012345678",
        password="password123",
    )

    user = create_user(db, user_data)

    wallet = db.query(Wallet).filter(
        Wallet.user_id == user.id
    ).first()

    assert wallet is not None
    assert wallet.currency == "EGP"


def test_duplicate_email_is_rejected(db):
    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        phone="01012345678",
        password="password123",
    )

    create_user(db, user_data)

    duplicate_user = UserCreate(
        full_name="Another User",
        email="test@example.com",
        phone="01098765432",
        password="password456",
    )

    result = create_user(db, duplicate_user)

    assert result is None

def test_duplicate_phone_is_rejected(db):
    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        phone="01012345678",
        password="password123",
    )

    create_user(db, user_data)

    duplicate_user = UserCreate(
        full_name="Another User",
        email="another@example.com",
        phone="01012345678",
        password="password456",
    )

    result = create_user(db, duplicate_user)

    assert result is None

def test_register_user_api(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/accounts/register",
            json={
                "full_name": "API Test User",
                "email": "api@example.com",
                "phone": "01011112222",
                "password": "password123"
            }
        )

        assert response.status_code == 201
        assert response.json()["email"] == "api@example.com"
        assert "password_hash" not in response.json()

    finally:
        app.dependency_overrides.clear()