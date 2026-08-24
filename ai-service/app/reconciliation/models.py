from dataclasses import dataclass
from typing import Optional, List


@dataclass
class ReconciliationResult:

    invoice_number: Optional[str]

    transaction_id: Optional[str]

    score: float

    status: str

    explanation: str

    evidence: List