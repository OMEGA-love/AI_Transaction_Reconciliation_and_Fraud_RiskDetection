import math
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=36)
    bank_account_id: str | None = Field(default=None, max_length=100)
    transaction_date: datetime
    description: str = Field(min_length=1, max_length=2000)
    amount: float
    balance_after: float | None = None
    transaction_type: str | None = Field(default=None, max_length=50)
    reference: str | None = Field(default=None, max_length=255)
    source_module: str | None = Field(default=None, max_length=100)
    source_id: str | None = Field(default=None, max_length=100)
    is_reconciled: bool = False

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError("amount must be a finite number greater than zero")
        return round(value, 2)
