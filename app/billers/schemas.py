cat << 'EOF' > app/billers/schemas.py
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BillerBase(BaseModel):
    name: str
    protocol_type: str
    is_active: bool = True


class BillerCreate(BillerBase):
    pass


class BillerUpdate(BaseModel):
    name: str | None = None
    protocol_type: str | None = None
    is_active: bool | None = None


class BillerResponse(BillerBase):
    biller_id: UUID
    promo_start_at: datetime | None = None
    promo_end_at: datetime | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class BillerServiceBase(BaseModel):
    name: str
    required_fields_json: dict = Field(default_factory=dict)
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None
    fee_type: str
    fee_value: Decimal
    is_active: bool = True


class BillerServiceCreate(BillerServiceBase):
    pass


class BillerServiceUpdate(BaseModel):
    name: str | None = None
    required_fields_json: dict | None = None
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None
    fee_type: str | None = None
    fee_value: Decimal | None = None
    is_active: bool | None = None


class BillerServiceResponse(BillerServiceBase):
    service_id: UUID
    biller_id: UUID

    model_config = ConfigDict(from_attributes=True)


class BillInquiryRequest(BaseModel):
    biller_id: UUID
    service_id: UUID
    fields: dict[str, str] = Field(default_factory=dict)


class BillInquiryResponse(BaseModel):
    biller_id: UUID
    service_id: UUID
    biller_name: str
    service_name: str
    bill_amount: Decimal
    fee: Decimal
    total_amount: Decimal
    currency: str = "EGP"
    status: str = "due"
EOF
