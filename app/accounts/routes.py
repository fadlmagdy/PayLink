
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.accounts.schemas import (
    UserCreate,
    UserResponse,
    WalletTopUpRequest,
)
from app.accounts.service import (
    create_user,
    get_transaction_history,
    get_wallet_balance,
    get_wallet_summary,
    top_up_wallet,
)
from app.database import SessionLocal

router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"]
)



def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),  # noqa: B008
):
    user = create_user(db, user_data)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or phone number already exists"
        )

    return user

@router.get("/{user_id}/wallet/balance")
def get_user_wallet_balance(
    user_id: int,
    db: Session = Depends(get_db),  # noqa: B008
):
    balance = get_wallet_balance(db, user_id)

    if balance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return {
        "user_id": user_id,
        "balance": format(balance, ".2f"),
    }

@router.get("/{user_id}/wallet")
def get_user_wallet(
    user_id: int,
    db: Session = Depends(get_db),  # noqa: B008
):
    summary = get_wallet_summary(db, user_id)

    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return {
        "user_id": user_id,
        "total_balance": format(summary["total_balance"], ".2f"),
        "held_balance": format(summary["held_balance"], ".2f"),
        "available_balance": format(summary["available_balance"], ".2f"),
    }


@router.post(
    "/{user_id}/wallet/top-up",
    status_code=status.HTTP_201_CREATED,
)
def top_up_user_wallet(
    user_id: int,
    top_up_data: WalletTopUpRequest,
    db: Session = Depends(get_db),  # noqa: B008
):
    ledger_entry = top_up_wallet(
        db,
        user_id,
        top_up_data.amount,
        top_up_data.payment_method,
    )

    if ledger_entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return {
        "message": "Wallet topped up successfully",
        "ledger_entry": {
            "id": ledger_entry.id,
            "wallet_id": ledger_entry.wallet_id,
            "entry_type": ledger_entry.entry_type,
            "amount": format(ledger_entry.amount, ".2f"),
            "description": ledger_entry.description,
        },
    }

@router.get("/{user_id}/wallet/transactions")
def get_user_transaction_history(
    user_id: int,
    db: Session = Depends(get_db),  # noqa: B008
):
    transactions = get_transaction_history(db, user_id)

    if transactions is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return [
        {
            "id": transaction.id,
            "wallet_id": transaction.wallet_id,
            "entry_type": transaction.entry_type,
            "amount": format(transaction.amount, ".2f"),
            "description": transaction.description,
            "created_at": transaction.created_at,
        }
        for transaction in transactions
    ]