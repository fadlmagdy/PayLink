import pytest

from app.payment_processing.domain import PaymentStatus, money, transition


def test_valid_payment_lifecycle():
    state = transition(PaymentStatus.INITIATED, PaymentStatus.FUNDS_HELD)
    state = transition(state, PaymentStatus.SENT_TO_BILLER)
    state = transition(state, PaymentStatus.COMPLETED)
    assert state == PaymentStatus.COMPLETED


def test_timeout_keeps_unknown_as_nonterminal():
    state = transition(PaymentStatus.SENT_TO_BILLER, PaymentStatus.UNKNOWN)
    assert state == PaymentStatus.UNKNOWN
    assert transition(state, PaymentStatus.FAILED) == PaymentStatus.FAILED


def test_invalid_transition_is_rejected():
    with pytest.raises(ValueError):
        transition(PaymentStatus.COMPLETED, PaymentStatus.FAILED)


@pytest.mark.parametrize("value", ["0", "-1", "NaN", "Infinity"])
def test_invalid_money_rejected(value):
    with pytest.raises(ValueError):
        money(value)


def test_money_uses_decimal_precision():
    assert money("10.105") == money("10.11")
