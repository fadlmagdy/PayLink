import hashlib
import hmac
import json
import os
from decimal import Decimal

import httpx

from app.biller_integration.base import BillerOutcome, BillerResponse


class ElectroCoAdapter:
    """ElectroCo API v2 adapter. Amounts are sent as integer piasters.

    API v2 contract assumption (the brief specifies changed fields, piasters and signing,
    but does not publish literal field names): account_reference, amount_piasters,
    client_reference and X-Signature.
    """
    code = "electroco"

    def __init__(self, base_url: str | None = None, signing_secret: str | None = None,
                 transport: httpx.BaseTransport | None = None):
        self.base_url = (base_url or os.getenv("ELECTROCO_URL", "http://electroco-mock:8101")).rstrip("/")
        self.signing_secret = signing_secret or os.getenv("ELECTROCO_SIGNING_SECRET", "local-electroco-secret")
        self.transport = transport

    def pay(self, *, account_reference: str, amount: str, payment_reference: str) -> BillerResponse:
        piasters = int(Decimal(str(amount)) * 100)
        payload = {
            "account_reference": account_reference,
            "amount_piasters": piasters,
            "client_reference": payment_reference,
        }
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
        signature = hmac.new(self.signing_secret.encode(), body, hashlib.sha256).hexdigest()
        with httpx.Client(transport=self.transport, timeout=1.0) as client:
            response = client.post(
                f"{self.base_url}/v2/payments",
                content=body,
                headers={"Content-Type": "application/json", "X-Signature": signature},
            )
            response.raise_for_status()
            data = response.json()
        status = str(data.get("status", "")).lower()
        if status in {"success", "completed"}:
            outcome = BillerOutcome.SUCCESS
        elif status in {"failed", "rejected"}:
            outcome = BillerOutcome.FAILED
        else:
            raise ValueError("ElectroCo returned an unsupported payment status")
        return BillerResponse(outcome, data.get("biller_reference"), data.get("message"))

    def inquire(self, fields: dict[str, str]) -> Decimal:
        payload = {"account_reference": str(fields.get("account_reference", ""))}
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
        signature = hmac.new(self.signing_secret.encode(), body, hashlib.sha256).hexdigest()
        with httpx.Client(transport=self.transport, timeout=1.0) as client:
            response = client.post(
                f"{self.base_url}/v2/inquiries",
                content=body,
                headers={"Content-Type": "application/json", "X-Signature": signature},
            )
            response.raise_for_status()
            data = response.json()
        if "amount_piasters" not in data:
            raise ValueError("ElectroCo inquiry response missing amount_piasters")
        return Decimal(int(data["amount_piasters"])) / Decimal(100)
