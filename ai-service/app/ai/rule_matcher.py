import re
from datetime import date, datetime
from difflib import SequenceMatcher

from app.ai.scorer import calculate_score
from app.reconciliation.status import classify_score, explain_score


def _as_float(value) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _amount_similarity(source, target) -> float:
    source_amount = _as_float(source)
    target_amount = _as_float(target)
    if source_amount <= 0 or target_amount <= 0:
        return 0.0
    difference_ratio = abs(source_amount - target_amount) / max(
        source_amount, target_amount
    )
    return round(max(0.0, 100.0 * (1.0 - difference_ratio)), 2)


def _as_datetime(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def _date_similarity(source, target) -> float:
    source_date = _as_datetime(source)
    target_date = _as_datetime(target)
    if source_date is None or target_date is None:
        return 50.0
    days = abs((source_date.date() - target_date.date()).days)
    return round(max(0.0, 100.0 - days * (100.0 / 14.0)), 2)


def _normalize_text(*values) -> str:
    text = " ".join(str(value or "") for value in values).lower()
    return " ".join(re.findall(r"[\w]+", text, flags=re.UNICODE))


def _content_similarity(transaction, invoice) -> float:
    transaction_text = _normalize_text(
        getattr(transaction, "description", ""),
        getattr(transaction, "reference", ""),
    )
    invoice_text = _normalize_text(
        getattr(invoice, "invoice_number", ""),
        getattr(invoice, "party_name", ""),
        getattr(invoice, "supplier", ""),
        getattr(invoice, "description", ""),
    )
    if not transaction_text or not invoice_text:
        return 0.0

    transaction_words = set(transaction_text.split())
    invoice_words = set(invoice_text.split())
    union = transaction_words | invoice_words
    word_score = len(transaction_words & invoice_words) / len(union) if union else 0
    sequence_score = SequenceMatcher(None, transaction_text, invoice_text).ratio()

    invoice_number = _normalize_text(getattr(invoice, "invoice_number", ""))
    reference_bonus = 1.0 if invoice_number and invoice_number in transaction_text else 0.0
    return round(100.0 * max(word_score, sequence_score, reference_bonus), 2)


def score_pair(transaction, invoice) -> dict:
    amount_score = _amount_similarity(transaction.amount, invoice.amount)
    date_score = _date_similarity(
        getattr(transaction, "transaction_date", None),
        getattr(invoice, "invoice_date", None),
    )
    content_score = _content_similarity(transaction, invoice)
    score = calculate_score(amount_score, date_score, content_score)
    status = classify_score(score)
    return {
        "invoice_id": invoice.id,
        "score": score,
        "status": status.value,
        "explanation": explain_score(score),
        "analysis": {
            "amountMatch": amount_score,
            "dateMatch": date_score,
            "contentMatch": content_score,
        },
    }
