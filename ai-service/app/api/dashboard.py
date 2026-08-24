from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.risk_service import analyze_transaction_risk
from app.database.connection import get_db
from app.database.models import ReconciliationResult, Transaction
from app.reconciliation.status import ReconciliationStatus, ReviewStatus


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    total_transaction = db.query(func.count(Transaction.id)).scalar() or 0
    total_amount = db.query(func.sum(Transaction.amount)).scalar() or 0
    matched = (
        db.query(func.count(ReconciliationResult.id))
        .filter(ReconciliationResult.status == ReconciliationStatus.MATCHED.value)
        .scalar()
        or 0
    )
    pending = (
        db.query(func.count(ReconciliationResult.id))
        .filter(ReconciliationResult.review_status == ReviewStatus.PENDING.value)
        .scalar()
        or 0
    )
    return {
        "totalTransaction": total_transaction,
        "totalAmount": float(total_amount),
        "matched": matched,
        "pending": pending,
    }


@router.get("/reconciliation-status")
def reconciliation_status(db: Session = Depends(get_db)):
    rows = (
        db.query(ReconciliationResult.status, func.count(ReconciliationResult.id))
        .group_by(ReconciliationResult.status)
        .all()
    )
    return [{"name": status, "value": count} for status, count in rows]


@router.get("/risk-summary")
def risk_summary(db: Session = Depends(get_db)):
    result = {"high": 0, "medium": 0, "low": 0}
    for item in db.query(Transaction).all():
        level = analyze_transaction_risk(item)["risk_level"].lower()
        if level in result:
            result[level] += 1
    return result


@router.get("/risk-top")
def risk_top(db: Session = Depends(get_db)):
    data = []
    for item in db.query(Transaction).all():
        risk = analyze_transaction_risk(item)
        data.append(
            {
                "id": item.id,
                "description": item.description,
                "amount": float(item.amount),
                "riskScore": risk["risk_score"],
                "riskLevel": risk["risk_level"],
                "reason": ", ".join(risk["reasons"]),
                "anomalyScore": risk["anomaly_score"],
                "isAnomaly": risk["is_anomaly"],
                "predictionSource": risk["prediction_source"],
                "modelVersion": risk["model_version"],
                "fallbackReason": risk["fallback_reason"],
            }
        )
    return sorted(data, key=lambda row: row["riskScore"], reverse=True)[:5]
