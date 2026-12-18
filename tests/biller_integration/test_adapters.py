import hashlib
import hmac
import json

import httpx

from app.biller_integration.adapters.aquaco import AquaCoAdapter
from app.biller_integration.adapters.electroco import ElectroCoAdapter
from app.biller_integration.adapters.topupnet import TopUpNetAdapter
from app.biller_integration.base import BillerOutcome


def test_electroco_v2_uses_piasters_and_hmac_signature():
    captured = {}
    secret = "test-secret"

    def handler(request):
        captured["body"] = request.content
        captured["signature"] = request.headers["X-Signature"]
        return httpx.Response(200, json={"status": "success", "biller_reference": "E-1"})

    adapter = ElectroCoAdapter("http://electroco", secret, httpx.MockTransport(handler))
    result = adapter.pay(account_reference="M-1", amount="12.50", payment_reference="PL-1")
    body = json.loads(captured["body"])
    assert body["amount_piasters"] == 1250
    expected = hmac.new(secret.encode(), captured["body"], hashlib.sha256).hexdigest()
    assert captured["signature"] == expected
    assert result.outcome == BillerOutcome.SUCCESS


def test_aquaco_sends_xml_and_maps_error_code():
    def handler(request):
        assert request.headers["Content-Type"].startswith("text/xml")
        return httpx.Response(200, content=b"<PaymentResponse><Status>failed</Status><ErrorCode>WATER_04</ErrorCode><Message>Amount exceeds bill</Message></PaymentResponse>")

    adapter = AquaCoAdapter("http://aquaco", httpx.MockTransport(handler))
    result = adapter.pay(account_reference="M-1", amount="20.00", payment_reference="PL-2")
    assert result.outcome == BillerOutcome.FAILED
    assert "Amount exceeds bill" in result.message


def test_topupnet_returns_accepted_for_async_callback():
    def handler(request):
        assert request.url.path == "/api/topups"
        return httpx.Response(200, json={"status": "accepted", "reference": "T-1"})

    adapter = TopUpNetAdapter("http://topupnet", httpx.MockTransport(handler))
    result = adapter.pay(account_reference="01000000000", amount="15.00", payment_reference="PL-3")
    assert result.outcome == BillerOutcome.ACCEPTED
    assert result.biller_reference == "T-1"
