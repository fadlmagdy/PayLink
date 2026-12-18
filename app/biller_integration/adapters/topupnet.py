import os
from decimal import Decimal

import httpx

from app.biller_integration.base import BillerOutcome, BillerResponse


class TopUpNetAdapter:
    code = "topupnet"

    def __init__(self, base_url: str | None = None, transport: httpx.BaseTransport | None = None):
        self.base_url = (base_url or os.getenv("TOPUPNET_URL", "http://topupnet-mock:8103")).rstrip("/")
        self.transport = transport

    def pay(self, *, account_reference: str, amount: str, payment_reference: str) -> BillerResponse:
        payload = {
            "phone_number": account_reference,
            "amount": amount,
            "client_reference": payment_reference,
        }
        with httpx.Client(transport=self.transport, timeout=3.0) as client:
            response = client.post(f"{self.base_url}/api/topups", json=payload)
            response.raise_for_status()
            data = response.json()
        if str(data.get("status", "")).lower() != "accepted":
            return BillerResponse(BillerOutcome.FAILED, data.get("reference"), data.get("message"))
        return BillerResponse(BillerOutcome.ACCEPTED, data.get("reference"), "Awaiting callback")

    def inquire(self, fields: dict[str, str]) -> Decimal:
        payload = {"phone_number": str(fields.get("phone_number", ""))}
        with httpx.Client(transport=self.transport, timeout=3.0) as client:
            response = client.post(f"{self.base_url}/api/inquiries", json=payload)
            response.raise_for_status()
            data = response.json()
        if "amount" not in data:
            raise ValueError("TopUpNet inquiry response missing amount")
        return Decimal(str(data["amount"]))
