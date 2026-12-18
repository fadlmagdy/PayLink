import hashlib
import hmac
from decimal import Decimal

import httpx
import pytest

from app.biller_integration.adapters.aquaco import AquaCoAdapter
from app.biller_integration.adapters.electroco import ElectroCoAdapter
from app.biller_integration.adapters.topupnet import TopUpNetAdapter
from app.biller_integration.factory import BillerFactory


def test_factory_returns_expected_adapters():
    assert isinstance(BillerFactory.create("aquaco"), AquaCoAdapter)
    assert isinstance(BillerFactory.create("electroco"), ElectroCoAdapter)
    assert isinstance(BillerFactory.create("topupnet"), TopUpNetAdapter)
    assert isinstance(BillerFactory.create("AQUACO"), AquaCoAdapter)


def test_factory_unsupported_biller():
    with pytest.raises(ValueError, match="Unsupported biller"):
        BillerFactory.create("unknown")


def test_aquaco_inquire_soap_xml():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/soap/inquiry"
        assert b"<MeterNumber>12345</MeterNumber>" in request.content
        xml = b"<InquiryResponse><Amount>250.50</Amount></InquiryResponse>"
        return httpx.Response(200, content=xml, headers={"Content-Type": "text/xml"})

    adapter = AquaCoAdapter(transport=httpx.MockTransport(handler))
    assert adapter.inquire({"meter_number": "12345"}) == Decimal("250.50")


def test_aquaco_inquire_missing_amount():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<InquiryResponse></InquiryResponse>")

    adapter = AquaCoAdapter(transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError, match="missing Amount"):
        adapter.inquire({"meter_number": "12345"})


def test_electroco_inquire_signed_json():
    secret = "test-secret"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v2/inquiries"
        expected_sig = hmac.new(secret.encode(), request.content, hashlib.sha256).hexdigest()
        assert request.headers["X-Signature"] == expected_sig
        return httpx.Response(200, json={"amount_piasters": 15075})

    adapter = ElectroCoAdapter(signing_secret=secret, transport=httpx.MockTransport(handler))
    assert adapter.inquire({"account_reference": "EL-99"}) == Decimal("150.75")


def test_electroco_inquire_missing_amount_piasters():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={})

    adapter = ElectroCoAdapter(transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError, match="missing amount_piasters"):
        adapter.inquire({"account_reference": "EL-99"})


def test_topupnet_inquire_rest_json():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/inquiries"
        return httpx.Response(200, json={"amount": "75.00"})

    adapter = TopUpNetAdapter(transport=httpx.MockTransport(handler))
    assert adapter.inquire({"phone_number": "01000000000"}) == Decimal("75.00")


def test_topupnet_inquire_missing_amount():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={})

    adapter = TopUpNetAdapter(transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError, match="missing amount"):
        adapter.inquire({"phone_number": "01000000000"})
