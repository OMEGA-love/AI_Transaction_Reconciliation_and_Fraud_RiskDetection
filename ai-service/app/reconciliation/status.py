from enum import Enum

from app.config import settings


MATCHED_THRESHOLD = settings.matched_threshold
SUGGESTED_THRESHOLD = settings.suggested_threshold


class ReconciliationStatus(str, Enum):
    MATCHED = "MATCHED"
    SUGGESTED = "SUGGESTED"
    UNMATCHED = "UNMATCHED"


class ReviewStatus(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"


def classify_score(score: float) -> ReconciliationStatus:
    normalized = max(0.0, min(100.0, float(score or 0)))
    if normalized >= MATCHED_THRESHOLD:
        return ReconciliationStatus.MATCHED
    if normalized >= SUGGESTED_THRESHOLD:
        return ReconciliationStatus.SUGGESTED
    return ReconciliationStatus.UNMATCHED


def explain_score(score: float) -> str:
    status = classify_score(score)
    if status == ReconciliationStatus.MATCHED:
        return "Confidence is high enough for an automatic match"
    if status == ReconciliationStatus.SUGGESTED:
        return "Possible match; user confirmation is required"
    return "No candidate reached the suggested matching threshold"
