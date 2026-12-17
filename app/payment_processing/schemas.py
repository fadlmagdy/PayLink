from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    customer_id: int = Field(gt=0)
    wallet_id: int = Field(gt=0)
    biller_code: str = Field(min_length=2, max_length=30)
    account_reference: str = Field(min_length=3, max_length=100)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    recipient: str = Field(default="", max_length=255)


class PaymentResponse(BaseModel):
    id: int
    reference: str
    customer_id: int
    wallet_id: int
    biller_code: str
    account_reference: str
    amount: Decimal
    currency: str
    status: str
    biller_reference: str | None = None
    failure_reason: str | None = None

    model_config = ConfigDict(from_attributes=True)


class BillerCallback(BaseModel):
    callback_id: str = Field(min_length=1, max_length=128)
    payment_reference: str = Field(min_length=1, max_length=40)
    status: str
    biller_reference: str | None = None
    recipient: str = ""
