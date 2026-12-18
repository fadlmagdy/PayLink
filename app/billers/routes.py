cat << 'EOF' > app/billers/routes.py
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.billers import service
from app.billers.schemas import (
    BillerCreate,
    BillerResponse,
    BillerServiceCreate,
    BillerServiceResponse,
    BillerServiceUpdate,
    BillerUpdate,
    BillInquiryRequest,
    BillInquiryResponse,
)
from app.database import get_db

router = APIRouter(
    prefix="/billers",
    tags=["Billers"]
)


# =========================
# Biller Endpoints
# =========================

@router.post(
    "/",
    response_model=BillerResponse,
    status_code=status.HTTP_201_CREATED
)
def create_biller(
    biller_data: BillerCreate,
    db: Annotated[Session, Depends(get_db)]
):
    return service.create_biller(db, biller_data)


@router.get(
    "/",
    response_model=list[BillerResponse]
)
def get_all_billers(db: Annotated[Session, Depends(get_db)]):
    return service.get_all_billers(db)


@router.get(
    "/active",
    response_model=list[BillerResponse]
)
def get_active_billers(db: Annotated[Session, Depends(get_db)]):
    return service.get_active_billers(db)


@router.get(
    "/{biller_id}",
    response_model=BillerResponse
)
def get_biller(
    biller_id: UUID,
    db: Annotated[Session, Depends(get_db)]
):
    biller = service.get_biller(db, biller_id)

    if biller is None:
        raise HTTPException(
            status_code=404,
            detail="Biller not found"
        )

    return biller


@router.put(
    "/{biller_id}",
    response_model=BillerResponse
)
def update_biller(
    biller_id: UUID,
    biller_data: BillerUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    biller = service.update_biller(
        db, biller_id, biller_data
    )

    if biller is None:
        raise HTTPException(
            status_code=404,
            detail="Biller not found"
        )

    return biller


@router.patch(
    "/{biller_id}/disable",
    response_model=BillerResponse
)
def disable_biller(
    biller_id: UUID,
    db: Annotated[Session, Depends(get_db)]
):
    biller = service.disable_biller(db, biller_id)

    if biller is None:
        raise HTTPException(
            status_code=404,
            detail="Biller not found"
        )

    return biller


# =========================
# Biller Services Endpoints
# =========================

@router.post(
    "/{biller_id}/services",
    response_model=BillerServiceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_biller_service(
    biller_id: UUID,
    service_data: BillerServiceCreate,
    db: Annotated[Session, Depends(get_db)]
):
    result = service.create_biller_service(
        db, biller_id, service_data
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Biller not found"
        )

    return result


@router.get(
    "/{biller_id}/services",
    response_model=list[BillerServiceResponse]
)
def get_biller_services(
    biller_id: UUID,
    db: Annotated[Session, Depends(get_db)]
):
    biller = service.get_biller(db, biller_id)

    if biller is None:
        raise HTTPException(
            status_code=404,
            detail="Biller not found"
        )

    return service.get_biller_services(db, biller_id)


@router.put(
    "/services/{service_id}",
    response_model=BillerServiceResponse
)
def update_biller_service(
    service_id: UUID,
    service_data: BillerServiceUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    result = service.update_biller_service(
        db, service_id, service_data
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    return result


@router.patch(
    "/services/{service_id}/disable",
    response_model=BillerServiceResponse
)
def disable_biller_service(
    service_id: UUID,
    db: Annotated[Session, Depends(get_db)]
):
    result = service.disable_biller_service(
        db, service_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    return result


# =========================
# Bill Inquiry Endpoint
# =========================

@router.post(
    "/inquire",
    response_model=BillInquiryResponse,
)
def inquire_bill(
    inquiry_data: BillInquiryRequest,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        return service.inquire_bill(db, inquiry_data)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
EOF
