
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.accounts.models import LedgerEntry, User, Wallet, WalletHold
from app.accounts.routes import get_db
from app.accounts.service import (
    get_wallet_balance,
    get_wallet_summary,
    top_up_wallet,
)
from app.main import app


def test_get_wallet_balance(db):
    user = User(
        full_name="Test User",
        email="test@example.com",
        phone="01012345678",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    entries = [
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("100.00"),
        ),
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="debit",
            amount=Decimal("30.00"),
        ),
    ]

    db.add_all(entries)
    db.commit()

    balance = get_wallet_balance(db, user.id)

    assert balance == Decimal("70.00")


def test_get_wallet_balance_without_wallet(db):
    user = User(
        full_name="Test User",
        email="no_wallet@example.com",
        phone="01098765432",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    balance = get_wallet_balance(db, user.id)

    assert balance is None


def test_get_wallet_balance_api(db):
    user = User(
        full_name="API Test User",
        email="wallet_api@example.com",
        phone="01011112222",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    db.add_all([
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("200.00"),
        ),
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="debit",
            amount=Decimal("50.00"),
        ),
    ])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.get(
            f"/accounts/{user.id}/wallet/balance"
        )

        assert response.status_code == 200
        assert response.json() == {
            "user_id": user.id,
            "balance": "150.00",
        }
    finally:
        app.dependency_overrides.clear()


def test_get_wallet_balance_api_without_wallet(db):
    user = User(
        full_name="No Wallet User",
        email="no_wallet_api@example.com",
        phone="01033334444",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.get(
            f"/accounts/{user.id}/wallet/balance"
        )

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Wallet not found"
        }
    finally:
        app.dependency_overrides.clear()


def test_get_wallet_summary(db):
    user = User(
        full_name="Summary User",
        email="summary@example.com",
        phone="01044445555",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    db.add_all([
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("1000.00"),
        ),
        WalletHold(
            wallet_id=wallet.id,
            payment_id=1,
            amount=Decimal("300.00"),
            status="held",
        ),
    ])
    db.commit()

    summary = get_wallet_summary(db, user.id)

    assert summary == {
        "total_balance": Decimal("1000.00"),
        "held_balance": Decimal("300.00"),
        "available_balance": Decimal("700.00"),
    }


def test_get_wallet_summary_without_holds(db):
    user = User(
        full_name="No Holds User",
        email="no_holds@example.com",
        phone="01055556666",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    db.add(
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("500.00"),
        )
    )
    db.commit()

    summary = get_wallet_summary(db, user.id)

    assert summary == {
        "total_balance": Decimal("500.00"),
        "held_balance": Decimal("0.00"),
        "available_balance": Decimal("500.00"),
    }


def test_get_wallet_summary_without_wallet(db):
    user = User(
        full_name="No Wallet Summary",
        email="no_wallet_summary@example.com",
        phone="01066667777",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    summary = get_wallet_summary(db, user.id)

    assert summary is None

def test_get_wallet_summary_api(db):
    user = User(
        full_name="Wallet Summary API",
        email="summary_api@example.com",
        phone="01077778888",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    db.add_all([
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("1000.00"),
        ),
        WalletHold(
            wallet_id=wallet.id,
            payment_id=1,
            amount=Decimal("300.00"),
            status="held",
        ),
    ])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.get(
            f"/accounts/{user.id}/wallet"
        )

        assert response.status_code == 200
        assert response.json() == {
            "user_id": user.id,
            "total_balance": "1000.00",
            "held_balance": "300.00",
            "available_balance": "700.00",
        }
    finally:
        app.dependency_overrides.clear()


def test_top_up_wallet_successfully(db):
    user = User(
        full_name="Top Up User",
        email="topup@example.com",
        phone="01088889999",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.commit()

    result = top_up_wallet(
        db,
        user.id,
        Decimal("500.00"),
        "simulated_card",
    )

    assert result is not None
    assert result.entry_type == "credit"
    assert result.amount == Decimal("500.00")
    assert result.description == "Wallet top-up via simulated_card"

    balance = get_wallet_balance(db, user.id)
    assert balance == Decimal("500.00")


def test_top_up_wallet_without_wallet(db):
    user = User(
        full_name="No Wallet Top Up",
        email="no_topup@example.com",
        phone="01099990000",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    result = top_up_wallet(
        db,
        user.id,
        Decimal("500.00"),
        "agent_cash",
    )

    assert result is None



@pytest.mark.parametrize(
    "payment_method",
    ["simulated_card", "agent_cash"],
)
def test_top_up_wallet_api(db, payment_method):
    user = User(
        full_name="Top Up API User",
        email=f"topup_{payment_method}@example.com",
        phone="01012345678" if payment_method == "simulated_card"
        else "01012345679",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.post(
            f"/accounts/{user.id}/wallet/top-up",
            json={
                "amount": "500.00",
                "payment_method": payment_method,
            },
        )

        assert response.status_code == 201

        data = response.json()
        assert data["message"] == "Wallet topped up successfully"
        assert data["ledger_entry"]["entry_type"] == "credit"
        assert data["ledger_entry"]["amount"] == "500.00"

        balance = get_wallet_balance(db, user.id)
        assert balance == Decimal("500.00")

    finally:
        app.dependency_overrides.clear()


def test_top_up_wallet_api_without_wallet(db):
    user = User(
        full_name="No Wallet API User",
        email="no_wallet_topup_api@example.com",
        phone="01012345680",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.post(
            f"/accounts/{user.id}/wallet/top-up",
            json={
                "amount": "500.00",
                "payment_method": "simulated_card",
            },
        )

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Wallet not found"
        }

    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "amount",
    ["0", "-100.00"],
)
def test_top_up_wallet_api_rejects_invalid_amount(db, amount):
    user = User(
        full_name="Invalid Amount User",
        email=f"invalid_amount_{amount.replace('-', 'n')}.example@example.com",
        phone="01012345681" if amount == "0" else "01012345682",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.post(
            f"/accounts/{user.id}/wallet/top-up",
            json={
                "amount": amount,
                "payment_method": "simulated_card",
            },
        )

        assert response.status_code == 422

    finally:
        app.dependency_overrides.clear()


def test_top_up_wallet_api_rejects_invalid_payment_method(db):
    user = User(
        full_name="Invalid Method User",
        email="invalid_method@example.com",
        phone="01012345683",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.post(
            f"/accounts/{user.id}/wallet/top-up",
            json={
                "amount": "500.00",
                "payment_method": "bitcoin",
            },
        )

        assert response.status_code == 422

    finally:
        app.dependency_overrides.clear()




def test_get_transaction_history_api(db):
    user = User(
        full_name="History User",
        email="history@example.com",
        phone="01088889999",
        password_hash="hashed_password",
    )
    db.add(user)
    db.flush()

    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.flush()

    db.add_all([
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="credit",
            amount=Decimal("500.00"),
            description="First top-up",
        ),
        LedgerEntry(
            wallet_id=wallet.id,
            entry_type="debit",
            amount=Decimal("100.00"),
            description="Payment",
        ),
    ])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.get(
            f"/accounts/{user.id}/wallet/transactions"
        )

        assert response.status_code == 200
        transactions = response.json()

        assert len(transactions) == 2
        assert transactions[0]["entry_type"] in ("credit", "debit")
        assert transactions[1]["amount"] in ("500.00", "100.00")
    finally:
        app.dependency_overrides.clear()


def test_get_transaction_history_api_without_wallet(db):
    user = User(
        full_name="No Wallet History",
        email="no_history@example.com",
        phone="01099990000",
        password_hash="hashed_password",
    )
    db.add(user)
    db.commit()

    app.dependency_overrides[get_db] = lambda: db

    try:
        client = TestClient(app)
        response = client.get(
            f"/accounts/{user.id}/wallet/transactions"
        )

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Wallet not found"
        }
    finally:
        app.dependency_overrides.clear()

