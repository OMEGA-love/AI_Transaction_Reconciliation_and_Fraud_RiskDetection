from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


MatchStatus = Literal["MATCHED", "SUGGESTED", "UNMATCHED"]
ReviewStatusValue = Literal["PENDING", "CONFIRMED", "REJECTED"]
PredictionSourceValue = Literal["ML_MODEL", "RULE_FALLBACK"]


class ReconciliationListItem(BaseModel):
    id: str
    transactionId: str
    invoiceId: str | None
    invoiceNumber: str | None
    transactionAmount: float
    invoiceAmount: float | None
    score: float
    status: MatchStatus
    reviewStatus: ReviewStatusValue
    explanation: str | None
    probability: float | None = None
    predictionSource: PredictionSourceValue | None = None
    modelVersion: str | None = None
    fallbackReason: str | None = None
    createdDate: datetime


class ReconciliationListResponse(BaseModel):
    items: list[ReconciliationListItem]
    total: int
    page: int
    pageSize: int


class TransactionDetail(BaseModel):
    id: str
    date: datetime
    amount: float
    description: str
    reference: str | None
    isReconciled: bool


class InvoiceDetail(BaseModel):
    id: str
    invoiceNumber: str
    invoiceDate: datetime | None
    partyName: str | None
    amount: float
    isReconciled: bool


class MatchAnalysis(BaseModel):
    amountMatch: float
    dateMatch: float
    contentMatch: float


class ReconciliationDetailResponse(BaseModel):
    id: str
    score: float
    status: MatchStatus
    reviewStatus: ReviewStatusValue
    reviewNote: str | None
    explanation: str | None
    probability: float | None = None
    predictionSource: PredictionSourceValue | None = None
    modelVersion: str | None = None
    fallbackReason: str | None = None
    transaction: TransactionDetail
    invoice: InvoiceDetail | None
    analysis: MatchAnalysis


class ReviewRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("note")
    @classmethod
    def normalize_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class ReviewResponse(BaseModel):
    id: str
    status: MatchStatus
    reviewStatus: ReviewStatusValue
    transactionReconciled: bool
    invoiceReconciled: bool | None
    message: str
