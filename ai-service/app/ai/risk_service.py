import logging

from app.ai.risk_detector import detect_risk
from app.ml.common.contracts import ModelUnavailableError, PredictionSource
from app.ml.risk.inference import get_risk_predictor


logger = logging.getLogger(__name__)


def analyze_transaction_risk(transaction) -> dict:
    try:
        result = get_risk_predictor().predict(transaction)
        logger.info(
            "Risk prediction transaction=%s source=%s model=%s score=%s",
            getattr(transaction, "id", None),
            result["prediction_source"],
            result["model_version"],
            result["risk_score"],
        )
        return result
    except ModelUnavailableError as exc:
        result = detect_risk(transaction)
        return {
            **result,
            "anomaly_score": None,
            "is_anomaly": None,
            "prediction_source": PredictionSource.RULE_FALLBACK.value,
            "model_version": None,
            "fallback_reason": exc.code,
        }
