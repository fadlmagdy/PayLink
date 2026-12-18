from app.notifications.models import Notification
from app.notifications.service import NotificationService


class FailingProvider:
    def send(self, recipient, message):
        raise RuntimeError("provider unavailable")


def test_notification_retries_three_attempts_then_undelivered(db):
    item = Notification(
        payment_reference="PL-1", recipient="01000000000",
        channel="sms", message="Payment failed", status="pending", attempts=0,
    )
    db.add(item)
    db.commit()
    service = NotificationService(db, sms_provider=FailingProvider())
    for _ in range(3):
        service.process_pending()
    db.refresh(item)
    assert item.attempts == 3
    assert item.status == "undelivered"
    assert item.last_error == "provider unavailable"


def test_successful_notification_is_marked_delivered(db):
    item = Notification(
        payment_reference="PL-2", recipient="01000000000",
        channel="sms", message="Payment completed", status="pending", attempts=0,
    )
    db.add(item)
    db.commit()
    service = NotificationService(db)
    service.process_pending()
    db.refresh(item)
    assert item.status == "delivered"
    assert item.attempts == 1
