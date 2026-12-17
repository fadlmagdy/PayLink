
from uuid import UUID

from sqlalchemy.orm import Session

from app.billers.models import Biller, BillerService
from app.billers.schemas import (
    BillerCreate,
    BillerUpdate,
    BillerServiceCreate,
    BillerServiceUpdate,
)


# =========================
# Biller Operations
# =========================

def create_biller(db: Session, biller_data: BillerCreate):
    biller = Biller(**biller_data.model_dump())

    db.add(biller)
    db.commit()
    db.refresh(biller)

    return biller


def get_biller(db: Session, biller_id: UUID):
    return db.query(Biller).filter(
        Biller.biller_id == biller_id
    ).first()


def get_all_billers(db: Session):
    return db.query(Biller).all()


def get_active_billers(db: Session):
    return db.query(Biller).filter(
        Biller.is_active == True
    ).all()


def update_biller(
    db: Session,
    biller_id: UUID,
    biller_data: BillerUpdate
):
    biller = get_biller(db, biller_id)

    if biller is None:
        return None

    update_data = biller_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(biller, key, value)

    db.commit()
    db.refresh(biller)

    return biller


def disable_biller(db: Session, biller_id: UUID):
    biller = get_biller(db, biller_id)

    if biller is None:
        return None

    biller.is_active = False

    db.commit()
    db.refresh(biller)

    return biller


# =========================
# Biller Service Operations
# =========================

def create_biller_service(
    db: Session,
    biller_id: UUID,
    service_data: BillerServiceCreate
):
    biller = get_biller(db, biller_id)

    if biller is None:
        return None

    service = BillerService(
        biller_id=biller_id,
        **service_data.model_dump()
    )

    db.add(service)
    db.commit()
    db.refresh(service)

    return service


def get_biller_services(
    db: Session,
    biller_id: UUID
):
    return db.query(BillerService).filter(
        BillerService.biller_id == biller_id,
        BillerService.is_active == True
    ).all()


def update_biller_service(
    db: Session,
    service_id: UUID,
    service_data: BillerServiceUpdate
):
    service = db.query(BillerService).filter(
        BillerService.service_id == service_id
    ).first()

    if service is None:
        return None

    update_data = service_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(service, key, value)

    db.commit()
    db.refresh(service)

    return service


def disable_biller_service(
    db: Session,
    service_id: UUID
):
    service = db.query(BillerService).filter(
        BillerService.service_id == service_id
    ).first()

    if service is None:
        return None

    service.is_active = False

    db.commit()
    db.refresh(service)

    return service
