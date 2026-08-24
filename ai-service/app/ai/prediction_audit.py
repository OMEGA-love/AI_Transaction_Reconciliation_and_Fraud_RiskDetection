import json
import uuid

from app.database.models import ModelPrediction
from app.ml.matching.features import FEATURE_SCHEMA_VERSION


def upsert_prediction(db, reconciliation, matching: dict) -> ModelPrediction:
    prediction = reconciliation.prediction
    if prediction is None:
        prediction = ModelPrediction(
            id=str(uuid.uuid4()), reconciliation=reconciliation
        )
        db.add(prediction)

    prediction.probability = matching.get("probability")
    prediction.predicted_status = matching["status"]
    prediction.prediction_source = matching["prediction_source"]
    prediction.model_version = matching.get("model_version")
    prediction.feature_schema_version = (
        FEATURE_SCHEMA_VERSION if matching.get("features") else None
    )
    prediction.feature_snapshot = json.dumps(
        matching.get("features", {}), ensure_ascii=False, sort_keys=True
    )
    prediction.fallback_reason = matching.get("fallback_reason")
    return prediction
