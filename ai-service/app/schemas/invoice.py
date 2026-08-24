import math
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InvoiceCreate(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    invoice_number: str = Field(min_length=1, max_length=100)
    invoice_date: datetime | None = None
    party_name: str | None = Field(default=None, max_length=255)
    supplier: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    amount: float

    @field_validator("invoice_date", mode="before")
    @classmethod
    def parse_invoice_date(cls, value):
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return value
        text = str(value).strip()
        for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, pattern)
            except ValueError:
                continue
        return value

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError("amount must be a finite number greater than zero")
        return round(value, 2)


InvoiceSchema = InvoiceCreate


class InvoiceListItem(BaseModel):
    id: str
    invoiceNumber: str
    invoiceDate: datetime | None
    partyName: str | None
    amount: float
    isReconciled: bool
    createdDate: datetime


class InvoiceListResponse(BaseModel):
    items: list[InvoiceListItem]
    total: int
    page: int
    pageSize: int


class InvoiceMatchResponse(BaseModel):
    reconciliationId: str
    transactionId: str
    score: float
    status: Literal["MATCHED", "SUGGESTED", "UNMATCHED"]
    probability: float | None = None
    predictionSource: Literal["ML_MODEL", "RULE_FALLBACK"]
    modelVersion: str | None = None
    fallbackReason: str | None = None


class InvoiceSaveResponse(BaseModel):
    message: str
    invoice: InvoiceListItem
    matching: InvoiceMatchResponse | None
