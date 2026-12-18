from sqlalchemy.orm import Session

from app.notifications.models import Notification
from app.notifications.providers import LoggingPushProvider, LoggingSMSProvider


class NotificationService:
    """Outbox-style notification queue; payment completion never depends on delivery."""

    def __init__(self, db: Session, sms_provider=None, push_provider=None):
        self.db = db
        self.providers = {
            "sms": sms_provider or LoggingSMSProvider(),
            "push": push_provider or LoggingPushProvider(),
        }

    @staticmethod
    def render(payment, status: str) -> str:
        if status == "Completed":
            return f"Your PayLink payment {payment.reference} was completed successfully. Amount: {payment.amount} EGP."
        return f"Your PayLink payment {payment.reference} failed. Reason: {payment.failure_reason or 'Biller rejected the payment'}."

    def enqueue_payment_result(self, payment, status: str, recipient: str) -> None:
        message = self.render(payment, status)
        for channel in ("sms", "push"):
            self.db.add(Notification(
                payment_reference=payment.reference,
                recipient=recipient,
                channel=channel,
                message=message,
                status="pending",
                attempts=0,
            ))

    def process_pending(self, limit: int = 100, max_attempts: int = 3) -> dict:
        pending = (
            self.db.query(Notification)
            .filter(Notification.status == "pending", Notification.attempts < max_attempts)
            .order_by(Notification.id)
            .limit(limit)
            .all()
        )
        delivered = failed = 0
        for item in pending:
            item.attempts += 1
            try:
                self.providers[item.channel].send(item.recipient, item.message)
                item.status = "delivered"
                delivered += 1
                item.last_error = None
            except Exception as exc:  # noqa: BLE001  # provider failures must not fail the payment
                item.last_error = str(exc)
                if item.attempts >= max_attempts:
                    item.status = "undelivered"
                    failed += 1
        self.db.commit()
        return {"delivered": delivered, "undelivered": failed}
