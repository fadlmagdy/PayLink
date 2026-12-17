from typing import Protocol


class NotificationProvider(Protocol):
    def send(self, recipient: str, message: str) -> None: ...


class LoggingSMSProvider:
    """Development provider. Replace with a real SMS gateway in production."""
    def send(self, recipient: str, message: str) -> None:
        print(f"[MOCK SMS] to={recipient}: {message}")


class LoggingPushProvider:
    """Development provider. Replace with a real push provider in production."""
    def send(self, recipient: str, message: str) -> None:
        print(f"[MOCK PUSH] to={recipient}: {message}")
