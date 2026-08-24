import math
import re
import unicodedata
from datetime import date, datetime
from difflib import SequenceMatcher


FEATURE_SCHEMA_VERSION = "matching-features-v1"
FEATURE_NAMES = (
    "amount_absolute_difference",
    "amount_relative_difference",
    "amount_ratio",
    "amount_exact_match",
    "date_difference_days",
    "same_day",
    "same_week",
    "same_month",
    "invoice_number_in_text",
    "invoice_number_reference_match",
    "invoice_number_similarity",
    "party_text_similarity",
    "description_similarity",
    "missing_invoice_date",
    "missing_transaction_date",
    "missing_reference",
)


def _value(record, name: str, default=None):
    if isinstance(record, dict):
        return record.get(name, default)
    return getattr(record, name, default)


def _number(value) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return 0.0
    return result if math.isfinite(result) else 0.0


def _datetime(value) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    text = str(value).strip()
    for pattern in (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y",
        "%m/%d/%y",
        "%d/%m/%Y",
    ):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(
            tzinfo=None
        )
    except ValueError:
        return None


def normalize_text(*values) -> str:
    text = " ".join(str(value or "") for value in values).casefold()
    text = "".join(
        character
        for character in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(character)
    )
    return " ".join(re.findall(r"[a-z0-9]+", text))


def text_similarity(source, target) -> float:
    left = normalize_text(source)
    right = normalize_text(target)
    if not left or not right:
        return 0.0
    left_words = set(left.split())
    right_words = set(right.split())
    union = left_words | right_words
    jaccard = len(left_words & right_words) / len(union) if union else 0.0
    sequence = SequenceMatcher(None, left, right).ratio()
    containment = 1.0 if left in right or right in left else 0.0
    return round(max(jaccard, sequence, containment), 6)


def build_pair_features(invoice, transaction) -> dict[str, float]:
    invoice_amount = _number(_value(invoice, "amount"))
    transaction_amount = _number(_value(transaction, "amount"))
    amount_difference = abs(invoice_amount - transaction_amount)
    amount_base = max(abs(invoice_amount), abs(transaction_amount), 1.0)

    invoice_date = _datetime(_value(invoice, "invoice_date"))
    transaction_date = _datetime(_value(transaction, "transaction_date"))
    if invoice_date is None or transaction_date is None:
        date_difference = 3650.0
        same_day = same_week = same_month = 0.0
    else:
        date_difference = float(abs((invoice_date.date() - transaction_date.date()).days))
        same_day = float(invoice_date.date() == transaction_date.date())
        same_week = float(
            invoice_date.isocalendar()[:2] == transaction_date.isocalendar()[:2]
        )
        same_month = float(
            (invoice_date.year, invoice_date.month)
            == (transaction_date.year, transaction_date.month)
        )

    invoice_number = normalize_text(_value(invoice, "invoice_number"))
    reference = normalize_text(_value(transaction, "reference"))
    transaction_text = normalize_text(
        _value(transaction, "description"),
        _value(transaction, "reference"),
    )
    invoice_text = normalize_text(
        _value(invoice, "invoice_number"),
        _value(invoice, "party_name"),
        _value(invoice, "supplier"),
        _value(invoice, "description"),
    )
    party_text = normalize_text(
        _value(invoice, "party_name"), _value(invoice, "supplier")
    )

    invoice_number_in_text = float(
        bool(invoice_number and invoice_number in transaction_text)
    )
    invoice_number_reference_match = float(
        bool(invoice_number and reference and invoice_number == reference)
    )

    values = {
        "amount_absolute_difference": amount_difference,
        "amount_relative_difference": amount_difference / amount_base,
        "amount_ratio": min(invoice_amount, transaction_amount) / amount_base,
        "amount_exact_match": float(
            invoice_amount > 0
            and transaction_amount > 0
            and round(invoice_amount, 2) == round(transaction_amount, 2)
        ),
        "date_difference_days": min(date_difference, 3650.0),
        "same_day": same_day,
        "same_week": same_week,
        "same_month": same_month,
        "invoice_number_in_text": invoice_number_in_text,
        "invoice_number_reference_match": invoice_number_reference_match,
        "invoice_number_similarity": text_similarity(
            invoice_number, transaction_text
        ),
        "party_text_similarity": text_similarity(party_text, transaction_text),
        "description_similarity": text_similarity(invoice_text, transaction_text),
        "missing_invoice_date": float(invoice_date is None),
        "missing_transaction_date": float(transaction_date is None),
        "missing_reference": float(not reference),
    }
    return values


def feature_vector(invoice, transaction) -> list[float]:
    features = build_pair_features(invoice, transaction)
    return [float(features[name]) for name in FEATURE_NAMES]
