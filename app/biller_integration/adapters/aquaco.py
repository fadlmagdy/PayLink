import os
import xml.etree.ElementTree as ET
from decimal import Decimal

import httpx

from app.biller_integration.base import BillerOutcome, BillerResponse


class AquaCoAdapter:
    code = "aquaco"

    def __init__(self, base_url: str | None = None, transport: httpx.BaseTransport | None = None):
        self.base_url = (base_url or os.getenv("AQUACO_URL", "http://aquaco-mock:8102")).rstrip("/")
        self.transport = transport

    def pay(self, *, account_reference: str, amount: str, payment_reference: str) -> BillerResponse:
        root = ET.Element("PaymentRequest")
        ET.SubElement(root, "MeterNumber").text = account_reference
        ET.SubElement(root, "Amount").text = amount
        ET.SubElement(root, "PayLinkReference").text = payment_reference
        xml_body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        with httpx.Client(transport=self.transport, timeout=4.5) as client:
            response = client.post(
                f"{self.base_url}/soap/payment",
                content=xml_body,
                headers={"Content-Type": "text/xml; charset=utf-8"},
            )
            response.raise_for_status()
            result = ET.fromstring(response.content)
        status = (result.findtext("Status") or "").strip().lower()
        error = result.findtext("ErrorCode")
        if status in {"success", "completed"}:
            return BillerResponse(BillerOutcome.SUCCESS, result.findtext("Reference"))
        if status in {"failed", "rejected"} or error:
            reason = result.findtext("Message") or f"AquaCo error: {error or 'payment rejected'}"
            return BillerResponse(BillerOutcome.FAILED, result.findtext("Reference"), reason)
        raise ValueError("AquaCo returned an unsupported response")

    def inquire(self, fields: dict[str, str]) -> Decimal:
        root = ET.Element("InquiryRequest")
        ET.SubElement(root, "MeterNumber").text = str(fields.get("meter_number", ""))
        xml_body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        with httpx.Client(transport=self.transport, timeout=4.5) as client:
            response = client.post(
                f"{self.base_url}/soap/inquiry",
                content=xml_body,
                headers={"Content-Type": "text/xml; charset=utf-8"},
            )
            response.raise_for_status()
            result = ET.fromstring(response.content)
        amount_text = result.findtext("Amount")
        if not amount_text:
            raise ValueError("AquaCo inquiry response missing Amount")
        return Decimal(amount_text.strip())
