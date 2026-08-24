import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.matcher import match_invoice
from app.ai.prediction_audit import upsert_prediction
from app.database.connection import get_db
from app.database.models import Invoice, ReconciliationResult, Transaction
from app.reconciliation.status import ReviewStatus
from app.schemas.invoice import InvoiceCreate, InvoiceListResponse, InvoiceSaveResponse


router = APIRouter(prefix="/api/invoice", tags=["Invoice"])


@router.get("", response_model=InvoiceListResponse)
def list_invoices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200, alias="pageSize"),
    db: Session = Depends(get_db),
):
    query = db.query(Invoice)
    total = query.count()
    invoices = (
        query.order_by(Invoice.created_date.desc(), Invoice.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": invoice.id,
                "invoiceNumber": invoice.invoice_number,
                "invoiceDate": invoice.invoice_date,
                "partyName": invoice.party_name or invoice.supplier,
                "amount": float(invoice.amount),
                "isReconciled": bool(invoice.is_reconciled),
                "createdDate": invoice.created_date,
            }
            for invoice in invoices
        ],
        "total": total,
        "page": page,
        "pageSize": page_size,
    }


@router.post("/save", status_code=201, response_model=InvoiceSaveResponse)
def save_invoice(data: InvoiceCreate, db: Session = Depends(get_db)):
    duplicate = (
        db.query(Invoice.id)
        .filter(func.lower(Invoice.invoice_number) == data.invoice_number.casefold())
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="invoice_number already exists")

    invoice = Invoice(
        id=str(uuid.uuid4()),
        invoice_number=data.invoice_number,
        invoice_date=data.invoice_date,
        party_name=data.party_name,
        supplier=data.supplier,
        description=data.description,
        amount=data.amount,
        is_reconciled=False,
    )
    db.add(invoice)
    db.flush()

    transactions = (
        db.query(Transaction)
        .filter(Transaction.is_reconciled.is_(False))
        .all()
    )
    best_transaction, matching = match_invoice(invoice, transactions)
    reconciliation = None
    if best_transaction is not None and matching is not None:
        reconciliation = (
            db.query(ReconciliationResult)
            .filter(
                ReconciliationResult.transaction_id == best_transaction.id,
                ReconciliationResult.review_status == ReviewStatus.PENDING.value,
            )
            .order_by(ReconciliationResult.created_date.desc())
            .first()
        )
        if reconciliation is None:
            reconciliation = ReconciliationResult(
                id=str(uuid.uuid4()), transaction_id=best_transaction.id
            )
            db.add(reconciliation)

        analysis = matching["analysis"]
        reconciliation.invoice_id = invoice.id
        reconciliation.score = matching["score"]
        reconciliation.status = matching["status"]
        reconciliation.explanation = matching["explanation"]
        reconciliation.amount_score = analysis["amountMatch"]
        reconciliation.date_score = analysis["dateMatch"]
        reconciliation.content_score = analysis["contentMatch"]
        upsert_prediction(db, reconciliation, matching)

    try:
        db.commit()
        db.refresh(invoice)
        if reconciliation is not None:
            db.refresh(reconciliation)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Invoice saved successfully",
        "invoice": {
            "id": invoice.id,
            "invoiceNumber": invoice.invoice_number,
            "invoiceDate": invoice.invoice_date,
            "partyName": invoice.party_name or invoice.supplier,
            "amount": float(invoice.amount),
            "isReconciled": bool(invoice.is_reconciled),
            "createdDate": invoice.created_date,
        },
        "matching": (
            {
                "reconciliationId": reconciliation.id,
                "transactionId": reconciliation.transaction_id,
                "score": float(reconciliation.score),
                "status": reconciliation.status,
                "probability": matching.get("probability"),
                "predictionSource": matching["prediction_source"],
                "modelVersion": matching.get("model_version"),
                "fallbackReason": matching.get("fallback_reason"),
            }
            if reconciliation is not None
            else None
        ),
    }
