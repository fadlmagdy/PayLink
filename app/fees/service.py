AGENT_COMMISSION_RATE = Decimal("0.40")


def calculate_agent_commission(fee: Decimal) -> Decimal:
    if fee < 0:
        raise ValueError("Fee cannot be negative")

    if fee == 0:
        return Decimal("0.00")

    return round_fee(fee * AGENT_COMMISSION_RATE)


def calculate_fee_breakdown(
    service: BillerService,
    biller: Biller,
    amount: Decimal,
    is_agent: bool = False,
) -> dict[str, Decimal]:
    fee = calculate_fee(service, biller, amount)
    commission = calculate_agent_commission(fee) if is_agent else Decimal("0.00")

    return {
        "fee": fee,
        "agent_commission": commission,
    }
