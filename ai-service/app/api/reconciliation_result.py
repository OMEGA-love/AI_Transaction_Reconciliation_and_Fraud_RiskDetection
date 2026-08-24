from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.reconciliation import (
    get_reconciliation_detail,
    list_reconciliations,
    review_reconciliation,
)
from app.database.connection import get_db
from app.reconciliation.status import ReviewStatus
from app.schemas.reconciliation import (
    ReconciliationDetailResponse,
    ReconciliationListResponse,
    ReviewRequest,
    ReviewResponse,
)


router = APIRouter(
    prefix="/api/reconciliation-result",
    tags=["Reconciliation Result (compatibility)"],
)


@router.get("/paging", response_model=ReconciliationListResponse)
def paging(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200, alias="pageSize"),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_reconciliations(db, page, page_size, status)


@router.get("/{id}", response_model=ReconciliationDetailResponse)
def get_detail(id: str, db: Session = Depends(get_db)):
    return get_reconciliation_detail(db, id)


@router.post("/{id}/confirm", response_model=ReviewResponse)
def confirm(
    id: str,
    payload: ReviewRequest | None = None,
    db: Session = Depends(get_db),
):
    return review_reconciliation(db, id, ReviewStatus.CONFIRMED, payload)


@router.post("/{id}/reject", response_model=ReviewResponse)
def reject(
    id: str,
    payload: ReviewRequest | None = None,
    db: Session = Depends(get_db),
):
    return review_reconciliation(db, id, ReviewStatus.REJECTED, payload)
