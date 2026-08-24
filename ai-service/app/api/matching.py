import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload

from app.ai.matcher import match_transaction
from app.ai.prediction_audit import upsert_prediction
from app.database.connection import get_db
from app.database.models import Invoice, ReconciliationResult, Transaction
from app.ml.matching.inference import get_matching_predictor
from app.reconciliation.status import (
    MATCHED_THRESHOLD,
    SUGGESTED_THRESHOLD,
    ReconciliationStatus,
    ReviewStatus,
)


router = APIRouter(prefix="/api/matching", tags=["Matching"])


@router.post("/run")
def run_matching(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()
    invoices = db.query(Invoice).all()
    existing_rows = (
        db.query(ReconciliationResult)
        .options(joinedload(ReconciliationResult.prediction))
        .order_by(ReconciliationResult.created_date.desc())
        .all()
    )
    existing_by_transaction: dict[str, ReconciliationResult] = {}
    for row in existing_rows:
        existing_by_transaction.setdefault(row.transaction_id, row)

    created = 0
    updated = 0
    skipped_reviewed = 0

    for transaction in transactions:
        item = existing_by_transaction.get(transaction.id)
        if item is not None and item.review_status != ReviewStatus.PENDING.value:
            skipped_reviewed += 1
            continue

        matching = match_transaction(transaction, invoices)
        if item is None:
            item = ReconciliationResult(
                id=str(uuid.uuid4()),
                transaction_id=transaction.id,
                review_status=ReviewStatus.PENDING.value,
            )
            db.add(item)
            existing_by_transaction[transaction.id] = item
            created += 1
        else:
            updated += 1

        if matching is None:
            matching = {
                "score": 0,
                "status": ReconciliationStatus.UNMATCHED.value,
                "explanation": "No invoices are available for matching",
                "analysis": {"amountMatch": 0, "dateMatch": 0, "contentMatch": 0},
                "probability": None,
                "prediction_source": "RULE_FALLBACK",
                "model_version": None,
                "fallback_reason": "NO_INVOICES_AVAILABLE",
                "features": {},
            }
            item.invoice_id = None
            item.score = matching["score"]
            item.status = matching["status"]
            item.explanation = matching["explanation"]
            item.amount_score = 0
            item.date_score = 0
            item.content_score = 0
        else:
            analysis = matching["analysis"]
            item.invoice_id = matching["invoice_id"]
            item.score = matching["score"]
            item.status = matching["status"]
            item.explanation = matching["explanation"]
            item.amount_score = analysis["amountMatch"]
            item.date_score = analysis["dateMatch"]
            item.content_score = analysis["contentMatch"]

        upsert_prediction(db, item, matching)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "message": "AI matching completed",
        "records": len(transactions) - skipped_reviewed,
        "created": created,
        "updated": updated,
        "skippedReviewed": skipped_reviewed,
        "thresholds": {
            "modelProbability": {
                "matched": get_matching_predictor().matched_threshold,
                "suggested": get_matching_predictor().suggested_threshold,
            },
            "ruleScore": {
                "matched": MATCHED_THRESHOLD,
                "suggested": SUGGESTED_THRESHOLD,
            },
        },
        "activeModelVersion": get_matching_predictor().model_version,
    }
