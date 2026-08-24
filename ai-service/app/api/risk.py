from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.risk_service import analyze_transaction_risk
from app.database.connection import get_db
from app.database.models import Transaction


router = APIRouter(prefix="/api/risk", tags=["Risk"])


def _risk_item(transaction, risk: dict) -> dict:
    return {
        "id": transaction.id,
        "description": transaction.description,
        "amount": float(transaction.amount),
        "riskScore": risk["risk_score"],
        "riskLevel": risk["risk_level"],
        "reason": ", ".join(risk["reasons"]),
        "anomalyScore": risk["anomaly_score"],
        "isAnomaly": risk["is_anomaly"],
        "predictionSource": risk["prediction_source"],
        "modelVersion": risk["model_version"],
        "fallbackReason": risk["fallback_reason"],
    }


@router.get("/transactions")
def get_risk_transactions(db: Session = Depends(get_db)):
    result = [
        _risk_item(item, analyze_transaction_risk(item))
        for item in db.query(Transaction).all()
    ]
    return sorted(result, key=lambda row: row["riskScore"], reverse=True)


@router.get("/summary")
def risk_summary(db: Session = Depends(get_db)):
    result = {"high": 0, "medium": 0, "low": 0}
    for item in db.query(Transaction).all():
        level = analyze_transaction_risk(item)["risk_level"].lower()
        if level in result:
            result[level] += 1
    return result
