import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import (
    Invoice,
    MatchingFeedback,
    ModelPrediction,
    ReconciliationResult,
    Transaction,
)
from app.reconciliation.status import ReconciliationStatus, ReviewStatus
from app.schemas.reconciliation import (
    ReconciliationDetailResponse,
    ReconciliationListResponse,
    ReviewRequest,
    ReviewResponse,
)


router = APIRouter(prefix="/api/reconciliation", tags=["Reconciliation"])


def _list_item(
    item: ReconciliationResult,
    transaction: Transaction,
    invoice: Invoice | None,
    prediction: ModelPrediction | None,
):
    return {
        "id": item.id,
        "transactionId": item.transaction_id,
        "invoiceId": item.invoice_id,
        "invoiceNumber": invoice.invoice_number if invoice else None,
        "transactionAmount": float(transaction.amount),
        "invoiceAmount": float(invoice.amount) if invoice else None,
        "score": float(item.score),
        "status": item.status,
        "reviewStatus": item.review_status,
        "explanation": item.explanation,
        "probability": prediction.probability if prediction else None,
        "predictionSource": prediction.prediction_source if prediction else None,
        "modelVersion": prediction.model_version if prediction else None,
        "fallbackReason": prediction.fallback_reason if prediction else None,
        "createdDate": item.created_date,
    }


def list_reconciliations(
    db: Session,
    page: int,
    page_size: int,
    status: str | None = None,
):
    query = (
        db.query(ReconciliationResult, Transaction, Invoice, ModelPrediction)
        .join(Transaction, Transaction.id == ReconciliationResult.transaction_id)
        .outerjoin(Invoice, Invoice.id == ReconciliationResult.invoice_id)
        .outerjoin(
            ModelPrediction,
            ModelPrediction.reconciliation_id == ReconciliationResult.id,
        )
    )
    if status:
        normalized_status = status.strip().upper()
        allowed = {value.value for value in ReconciliationStatus}
        if normalized_status not in allowed:
            raise HTTPException(
                status_code=422,
                detail=f"status must be one of: {', '.join(sorted(allowed))}",
            )
        query = query.filter(ReconciliationResult.status == normalized_status)

    total = query.count()
    rows = (
        query.order_by(
            ReconciliationResult.created_date.desc(), ReconciliationResult.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            _list_item(item, transaction, invoice, prediction)
            for item, transaction, invoice, prediction in rows
        ],
        "total": total,
        "page": page,
        "pageSize": page_size,
    }


@router.get("", response_model=ReconciliationListResponse)
def get_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200, alias="pageSize"),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_reconciliations(db, page, page_size, status)


def get_reconciliation_detail(db: Session, reconciliation_id: str):
    item = (
        db.query(ReconciliationResult)
        .options(
            joinedload(ReconciliationResult.transaction),
            joinedload(ReconciliationResult.invoice),
            joinedload(ReconciliationResult.prediction),
        )
        .filter(ReconciliationResult.id == reconciliation_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Reconciliation result not found")
    if item.transaction is None:
        raise HTTPException(
            status_code=409, detail="The reconciliation transaction no longer exists"
        )

    transaction = item.transaction
    invoice = item.invoice
    prediction = item.prediction
    return {
        "id": item.id,
        "score": float(item.score),
        "status": item.status,
        "reviewStatus": item.review_status,
        "reviewNote": item.review_note,
        "explanation": item.explanation,
        "probability": prediction.probability if prediction else None,
        "predictionSource": prediction.prediction_source if prediction else None,
        "modelVersion": prediction.model_version if prediction else None,
        "fallbackReason": prediction.fallback_reason if prediction else None,
        "transaction": {
            "id": transaction.id,
            "date": transaction.transaction_date,
            "amount": float(transaction.amount),
            "description": transaction.description,
            "reference": transaction.reference,
            "isReconciled": bool(transaction.is_reconciled),
        },
        "invoice": (
            {
                "id": invoice.id,
                "invoiceNumber": invoice.invoice_number,
                "invoiceDate": invoice.invoice_date,
                "partyName": invoice.party_name or invoice.supplier,
                "amount": float(invoice.amount),
                "isReconciled": bool(invoice.is_reconciled),
            }
            if invoice
            else None
        ),
        "analysis": {
            "amountMatch": float(item.amount_score or 0),
            "dateMatch": float(item.date_score or 0),
            "contentMatch": float(item.content_score or 0),
        },
    }


@router.get("/{id}", response_model=ReconciliationDetailResponse)
def detail(id: str, db: Session = Depends(get_db)):
    return get_reconciliation_detail(db, id)


def review_reconciliation(
    db: Session,
    reconciliation_id: str,
    action: ReviewStatus,
    payload: ReviewRequest | None = None,
):
    item = (
        db.query(ReconciliationResult)
        .filter(ReconciliationResult.id == reconciliation_id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Reconciliation result not found")

    transaction = db.query(Transaction).filter(Transaction.id == item.transaction_id).first()
    invoice = (
        db.query(Invoice).filter(Invoice.id == item.invoice_id).first()
        if item.invoice_id
        else None
    )
    if transaction is None:
        raise HTTPException(
            status_code=409, detail="The reconciliation transaction no longer exists"
        )

    note = payload.note if payload else None
    now = datetime.utcnow()
    prediction = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.reconciliation_id == item.id)
        .first()
    )
    predicted_status = prediction.predicted_status if prediction else item.status
    predicted_probability = prediction.probability if prediction else None
    prediction_source = (
        prediction.prediction_source if prediction else "RULE_FALLBACK"
    )
    model_version = prediction.model_version if prediction else None

    if action == ReviewStatus.CONFIRMED:
        if invoice is None:
            raise HTTPException(
                status_code=409,
                detail="An unmatched result without an invoice cannot be confirmed",
            )
        conflict = (
            db.query(ReconciliationResult.id)
            .filter(
                ReconciliationResult.id != item.id,
                ReconciliationResult.review_status == ReviewStatus.CONFIRMED.value,
                or_(
                    ReconciliationResult.transaction_id == item.transaction_id,
                    ReconciliationResult.invoice_id == item.invoice_id,
                ),
            )
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=409,
                detail="The transaction or invoice is already confirmed in another reconciliation",
            )

        item.status = ReconciliationStatus.MATCHED.value
        item.review_status = ReviewStatus.CONFIRMED.value
        item.review_note = note or "User confirmed the reconciliation"
        transaction.is_reconciled = True
        invoice.is_reconciled = True
        message = "Reconciliation confirmed"
    else:
        item.status = ReconciliationStatus.UNMATCHED.value
        item.review_status = ReviewStatus.REJECTED.value
        item.review_note = note or "User rejected the reconciliation"

        other_confirmed = (
            db.query(ReconciliationResult.id)
            .filter(
                ReconciliationResult.id != item.id,
                ReconciliationResult.review_status == ReviewStatus.CONFIRMED.value,
                or_(
                    ReconciliationResult.transaction_id == item.transaction_id,
                    ReconciliationResult.invoice_id == item.invoice_id,
                ),
            )
            .first()
        )
        if other_confirmed is None:
            transaction.is_reconciled = False
            if invoice is not None:
                invoice.is_reconciled = False
        message = "Reconciliation rejected"

    db.add(
        MatchingFeedback(
            id=str(uuid.uuid4()),
            reconciliation_id=item.id,
            transaction_id=item.transaction_id,
            invoice_id=item.invoice_id,
            predicted_status=predicted_status,
            probability=predicted_probability,
            final_label=action == ReviewStatus.CONFIRMED,
            prediction_source=prediction_source,
            model_version=model_version,
            reviewed_date=now,
        )
    )

    item.reviewed_date = now
    item.updated_date = now

    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise

    return {
        "id": item.id,
        "status": item.status,
        "reviewStatus": item.review_status,
        "transactionReconciled": bool(transaction.is_reconciled),
        "invoiceReconciled": bool(invoice.is_reconciled) if invoice else None,
        "message": message,
    }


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
