from enum import Enum


class PredictionSource(str, Enum):
    ML_MODEL = "ML_MODEL"
    RULE_FALLBACK = "RULE_FALLBACK"


class ModelUnavailableError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message
