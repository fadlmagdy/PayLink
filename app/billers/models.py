
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Biller(Base):
    __tablename__ = "billers"

    biller_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(String, unique=True, nullable=False)
    protocol_type = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    promo_start_at = Column(DateTime(timezone=True))
    promo_end_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True))

    services = relationship(
        "BillerService",
        back_populates="biller"
    )


class BillerService(Base):
    __tablename__ = "biller_services"

    service_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    biller_id = Column(
        UUID(as_uuid=True),
        ForeignKey("billers.biller_id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    required_fields_json = Column(JSON, nullable=False)

    min_amount = Column(Numeric(12, 2))
    max_amount = Column(Numeric(12, 2))

    fee_type = Column(String, nullable=False)
    fee_value = Column(Numeric(12, 2), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    biller = relationship(
        "Biller",
        back_populates="services"
    )
