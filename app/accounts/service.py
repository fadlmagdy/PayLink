
from decimal import Decimal

from passlib.context import CryptContext
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.accounts.models import LedgerEntry, User, Wallet, WalletHold
from app.accounts.schemas import UserCreate
from app.audit.models import AuditLog

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_user(db: Session, user_data: UserCreate):
    existing_user = (
        db.query(User)
        .filter(
            (User.email == user_data.email)
            | (User.phone == user_data.phone)
        )
        .first()
    )

    if existing_user:
        return None

    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hash_password(user_data.password),
    )

    db.add(new_user)

    try:
        db.flush()
        new_wallet = Wallet(user_id=new_user.id)
        db.add(new_wallet)
        db.commit()
        db.refresh(new_user)
        return new_user

    except Exception:
        db.rollback()
        raise


def get_wallet_balance(db: Session, user_id: int):
    wallet = db.query(Wallet).filter(
        Wallet.user_id == user_id
    ).first()

    if wallet is None:
        return None

    balance = (
        db.query(
            func.coalesce(
                func.sum(
                    case(
                        (LedgerEntry.entry_type == "credit", LedgerEntry.amount),
                        (LedgerEntry.entry_type == "debit", -LedgerEntry.amount),
                        else_=Decimal("0.00"),
                    )
                ),
                Decimal("0.00"),
            )
        )
        .filter(LedgerEntry.wallet_id == wallet.id)
        .scalar()
    )

    return balance


def get_wallet_summary(db: Session, user_id: int):
    wallet = db.query(Wallet).filter(
        Wallet.user_id == user_id
    ).first()

    if wallet is None:
        return None

    total_balance = get_wallet_balance(db, user_id)

    held_balance = (
        db.query(
            func.coalesce(
                func.sum(WalletHold.amount),
                Decimal("0.00"),
            )
        )
        .filter(
            WalletHold.wallet_id == wallet.id,
            WalletHold.status == "held",
        )
        .scalar()
    )

    available_balance = total_balance - held_balance

    return {
        "total_balance": total_balance,
        "held_balance": held_balance,
        "available_balance": available_balance,
    }


def top_up_wallet(
    db: Session,
    user_id: int,
    amount: Decimal,
    payment_method: str,
):
    wallet = db.query(Wallet).filter(
        Wallet.user_id == user_id
    ).first()

    if wallet is None:
        return None

    ledger_entry = LedgerEntry(
        wallet_id=wallet.id,
        entry_type="credit",
        amount=amount,
        description=f"Wallet top-up via {payment_method}",
    )

    try:
        db.add(ledger_entry)
        db.flush()

        audit_log = AuditLog(
            action="wallet.top_up",
            actor_type="customer",
            actor_id=user_id,
            wallet_id=wallet.id,
            ledger_entry_id=ledger_entry.id,
            amount=amount,
            currency=wallet.currency,
            reason=f"Wallet top-up via {payment_method}",
        )

        db.add(audit_log)
        db.commit()
        db.refresh(ledger_entry)

        return ledger_entry

    except Exception:
        db.rollback()
        raise


def get_transaction_history(db: Session, user_id: int):
    wallet = db.query(Wallet).filter(
        Wallet.user_id == user_id
    ).first()

    if wallet is None:
        return None

    return (
        db.query(LedgerEntry)
        .filter(LedgerEntry.wallet_id == wallet.id)
        .order_by(LedgerEntry.created_at.desc())
        .all()
    )
