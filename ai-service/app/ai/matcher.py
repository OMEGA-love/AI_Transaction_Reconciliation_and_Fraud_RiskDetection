from typing import Iterable

from app.ai.rule_matcher import score_pair as rule_score_pair
from app.ml.common.contracts import ModelUnavailableError, PredictionSource
from app.ml.matching.inference import get_matching_predictor


def score_pair(transaction, invoice) -> dict:
    rule_result = rule_score_pair(transaction, invoice)
    try:
        prediction = get_matching_predictor().predict(invoice, transaction)
        return {
            "invoice_id": invoice.id,
            "analysis": rule_result["analysis"],
            **prediction,
        }
    except ModelUnavailableError as exc:
        return {
            **rule_result,
            "probability": None,
            "prediction_source": PredictionSource.RULE_FALLBACK.value,
            "model_version": None,
            "fallback_reason": exc.code,
            "features": {},
        }


def match_transaction(transaction, invoices: Iterable) -> dict | None:
    best = None
    for invoice in invoices:
        candidate = score_pair(transaction, invoice)
        if best is None or candidate["score"] > best["score"]:
            best = candidate
    return best


def match_invoice(invoice, transactions: Iterable) -> tuple[object | None, dict | None]:
    best_transaction = None
    best_result = None
    for transaction in transactions:
        candidate = score_pair(transaction, invoice)
        if best_result is None or candidate["score"] > best_result["score"]:
            best_transaction = transaction
            best_result = candidate
    return best_transaction, best_result
