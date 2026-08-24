import math
from datetime import date, datetime


FEATURE_SCHEMA_VERSION = "risk-features-v1"
FEATURE_NAMES = (
    "amount_log",
    "amount_ratio_to_account_mean",
    "amount_zscore_by_account",
    "hour",
    "day_of_week",
    "is_night",
    "balance_log",
    "is_credit",
)


def _value(record, name: str, default=None):
    if isinstance(record, dict):
        return record.get(name, default)
    return getattr(record, name, default)


def _number(value) -> float:
    try:
        result = float(value or 0)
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
    ):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    return None


def account_statistics(records: list[dict]) -> tuple[dict[str, dict], dict]:
    grouped: dict[str, list[float]] = {}
    all_amounts: list[float] = []
    for record in records:
        amount = _number(_value(record, "amount"))
        account_id = str(_value(record, "bank_account_id", "") or "")
        grouped.setdefault(account_id, []).append(amount)
        all_amounts.append(amount)

    def statistics(values: list[float]) -> dict:
        mean = sum(values) / max(len(values), 1)
        variance = sum((value - mean) ** 2 for value in values) / max(len(values), 1)
        return {"mean": mean, "std": max(math.sqrt(variance), 1.0)}

    global_stats = statistics(all_amounts or [0.0])
    return {key: statistics(values) for key, values in grouped.items()}, global_stats


def build_risk_features(
    transaction, account_stats: dict[str, dict], global_stats: dict
) -> dict[str, float]:
    amount = max(0.0, _number(_value(transaction, "amount")))
    balance = max(0.0, _number(_value(transaction, "balance_after")))
    account_id = str(_value(transaction, "bank_account_id", "") or "")
    statistics = account_stats.get(account_id, global_stats)
    mean = max(float(statistics.get("mean", 0)), 1.0)
    std = max(float(statistics.get("std", 1)), 1.0)
    transaction_date = _datetime(_value(transaction, "transaction_date"))
    hour = float(transaction_date.hour if transaction_date else 0)
    day_of_week = float(transaction_date.weekday() if transaction_date else 0)
    transaction_type = str(_value(transaction, "transaction_type", "") or "").casefold()
    return {
        "amount_log": math.log1p(amount),
        "amount_ratio_to_account_mean": amount / mean,
        "amount_zscore_by_account": (amount - mean) / std,
        "hour": hour,
        "day_of_week": day_of_week,
        "is_night": float(hour < 6 or hour >= 22),
        "balance_log": math.log1p(balance),
        "is_credit": float(transaction_type in {"credit", "c", "cash_in"}),
    }


def feature_vector(
    transaction, account_stats: dict[str, dict], global_stats: dict
) -> list[float]:
    features = build_risk_features(transaction, account_stats, global_stats)
    return [float(features[name]) for name in FEATURE_NAMES]
