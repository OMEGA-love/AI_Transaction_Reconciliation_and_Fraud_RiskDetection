from dataclasses import dataclass


@dataclass
class MatchEvidence:

    field: str

    source_value: str

    target_value: str

    score: float

    weight_score: float