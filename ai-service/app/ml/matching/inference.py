import logging
from pathlib import Path

from app.config import settings
from app.ml.common.artifact import load_metadata, verify_artifact
from app.ml.common.contracts import ModelUnavailableError, PredictionSource
from app.ml.matching.features import (
    FEATURE_NAMES,
    FEATURE_SCHEMA_VERSION,
    build_pair_features,
    feature_vector,
)


logger = logging.getLogger(__name__)


class MatchingPredictor:
    def __init__(
        self,
        *,
        enabled: bool,
        artifact_path: Path,
        metadata_path: Path,
        matched_threshold: float,
        suggested_threshold: float,
    ):
        self.enabled = enabled
        self.artifact_path = artifact_path
        self.metadata_path = metadata_path
        self.matched_threshold = matched_threshold
        self.suggested_threshold = suggested_threshold
        self.pipeline = None
        self.metadata: dict | None = None
        self.unavailable: ModelUnavailableError | None = None

    @property
    def is_available(self) -> bool:
        return self.pipeline is not None and self.metadata is not None

    @property
    def model_version(self) -> str | None:
        return str(self.metadata["modelVersion"]) if self.metadata else None

    def load(self) -> bool:
        self.pipeline = None
        self.metadata = None
        self.unavailable = None
        if not self.enabled:
            self.unavailable = ModelUnavailableError(
                "MODEL_DISABLED", "Matching model is disabled"
            )
            return False
        try:
            metadata = load_metadata(self.metadata_path)
            verify_artifact(self.artifact_path, metadata)
            if metadata["featureSchemaVersion"] != FEATURE_SCHEMA_VERSION:
                raise ModelUnavailableError(
                    "FEATURE_SCHEMA_MISMATCH",
                    "Matching model feature schema is not supported",
                )
            try:
                metadata_matched = float(metadata["matchedThreshold"])
                metadata_suggested = float(metadata["suggestedThreshold"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ModelUnavailableError(
                    "METADATA_INVALID",
                    "Matching metadata has invalid probability thresholds",
                ) from exc
            if not (
                0 <= metadata_suggested < metadata_matched <= 1
            ):
                raise ModelUnavailableError(
                    "METADATA_INVALID",
                    "Matching metadata probability thresholds are out of range",
                )
            try:
                import joblib
            except ImportError as exc:
                raise ModelUnavailableError(
                    "DEPENDENCY_UNAVAILABLE", "joblib is not installed"
                ) from exc
            artifact = joblib.load(self.artifact_path)
            if artifact.get("model_version") != metadata["modelVersion"]:
                raise ModelUnavailableError(
                    "ARTIFACT_INVALID",
                    "Matching artifact version does not match its metadata",
                )
            if tuple(artifact.get("feature_names", ())) != FEATURE_NAMES:
                raise ModelUnavailableError(
                    "FEATURE_SCHEMA_MISMATCH",
                    "Matching artifact feature order is not supported",
                )
            pipeline = artifact.get("model")
            if pipeline is None or not hasattr(pipeline, "predict_proba"):
                raise ModelUnavailableError(
                    "ARTIFACT_INVALID", "Matching artifact has no probability model"
                )
            self.pipeline = pipeline
            self.metadata = metadata
            logger.info("Loaded matching model version %s", self.model_version)
            return True
        except ModelUnavailableError as exc:
            self.unavailable = exc
            logger.warning("Matching model unavailable: %s - %s", exc.code, exc.message)
            return False
        except Exception as exc:
            self.unavailable = ModelUnavailableError(
                "ARTIFACT_INVALID", "Matching artifact could not be loaded"
            )
            logger.exception("Matching model could not be loaded")
            return False

    def unload(self) -> None:
        self.pipeline = None
        self.metadata = None

    def predict(self, invoice, transaction) -> dict:
        if not self.is_available:
            unavailable = self.unavailable or ModelUnavailableError(
                "MODEL_NOT_LOADED", "Matching model has not been loaded"
            )
            raise unavailable
        try:
            probabilities = self.pipeline.predict_proba(
                [feature_vector(invoice, transaction)]
            )[0]
            classes = list(self.pipeline.classes_)
            positive_index = classes.index(1)
            probability = float(probabilities[positive_index])
        except ModelUnavailableError:
            raise
        except Exception as exc:
            raise ModelUnavailableError(
                "PREDICTION_FAILED", "Matching model prediction failed"
            ) from exc
        if not 0 <= probability <= 1:
            raise ModelUnavailableError(
                "INVALID_PROBABILITY", "Matching model returned an invalid probability"
            )
        if probability >= self.matched_threshold:
            status = "MATCHED"
            explanation = "Trained model predicts a high-confidence match"
        elif probability >= self.suggested_threshold:
            status = "SUGGESTED"
            explanation = "Trained model found a possible match requiring review"
        else:
            status = "UNMATCHED"
            explanation = "Trained model probability is below the suggested threshold"
        return {
            "probability": round(probability, 6),
            "score": round(probability * 100.0, 2),
            "status": status,
            "explanation": explanation,
            "prediction_source": PredictionSource.ML_MODEL.value,
            "model_version": self.model_version,
            "fallback_reason": None,
            "features": build_pair_features(invoice, transaction),
        }


_predictor = MatchingPredictor(
    enabled=settings.matching_model_enabled,
    artifact_path=settings.matching_model_path,
    metadata_path=settings.matching_model_metadata_path,
    matched_threshold=settings.matching_model_matched_threshold,
    suggested_threshold=settings.matching_model_suggested_threshold,
)


def get_matching_predictor() -> MatchingPredictor:
    return _predictor
