
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=8)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)

class WalletResponse(BaseModel):
    id: int
    user_id: int
    currency: str
    balance: Decimal = Decimal("0.00")

    model_config = ConfigDict(from_attributes=True)


class LedgerEntryResponse(BaseModel):
    id: int
    wallet_id: int
    entry_type: str
    amount: Decimal
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)



class WalletHoldResponse(BaseModel):
    id: int
    wallet_id: int
    payment_id: int
    amount: Decimal
    status: str

    model_config = ConfigDict(from_attributes=True)
