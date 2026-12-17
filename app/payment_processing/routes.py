from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.notifications.service import NotificationService
from app.payment_processing.models import Payment
from app.payment_processing.schemas import (
    BillerCallback,
    PaymentCreate,
    PaymentResponse,
)
from app.payment_processing.service import (
    IdempotencyConflict,
    PaymentError,
    PaymentService,
)
from app.payment_processing.wallet import InsufficientFunds, WalletError

router = APIRouter(prefix="/payments", tags=["Payment Processing"])


@router.post("", response_model=PaymentResponse, status_code=201)
def create_payment(
    payload: PaymentCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: Session = Depends(get_db),  # noqa: B008
):
    service = PaymentService(db)
    try:
        return service.create_payment(
            customer_id=payload.customer_id,
            wallet_id=payload.wallet_id,
            biller_code=payload.biller_code,
            account_reference=payload.account_reference,
            amount=payload.amount,
            idempotency_key=idempotency_key,
            recipient=payload.recipient,
        )
    except IdempotencyConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except InsufficientFunds as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (PaymentError, WalletError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{reference}", response_model=PaymentResponse)
def get_payment(reference: str, db: Session = Depends(get_db)):  # noqa: B008
    payment = db.query(Payment).filter_by(reference=reference).one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.post("/callbacks/topupnet")
def topupnet_callback(payload: BillerCallback, db: Session = Depends(get_db)):  # noqa: B008
    service = PaymentService(db)
    try:
        payment, processed = service.process_callback(
            biller_code="topupnet",
            callback_id=payload.callback_id,
            payment_reference=payload.payment_reference,
            status=payload.status,
            biller_reference=payload.biller_reference,
            recipient=payload.recipient,
        )
    except PaymentError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"payment": PaymentResponse.model_validate(payment), "processed": processed}


@router.post("/notifications/process", tags=["Notifications"])
def process_notifications(db: Session = Depends(get_db)):  # noqa: B008
    return NotificationService(db).process_pending()
