import logging
from pathlib import Path

from app.config import settings
from app.ml.common.artifact import load_metadata, verify_artifact
from app.ml.common.contracts import ModelUnavailableError, PredictionSource
from app.ml.risk.features import FEATURE_NAMES, FEATURE_SCHEMA_VERSION, feature_vector


logger = logging.getLogger(__name__)


class RiskPredictor:
    def __init__(
        self,
        *,
        enabled: bool,
        artifact_path: Path,
        metadata_path: Path,
    ):
        self.enabled = enabled
        self.artifact_path = artifact_path
        self.metadata_path = metadata_path
        self.estimator = None
        self.account_stats: dict[str, dict] = {}
        self.global_stats: dict = {}
        self.threshold = 0.0
        self.score_low = 0.0
        self.score_high = 1.0
        self.metadata: dict | None = None
        self.unavailable: ModelUnavailableError | None = None

    @property
    def is_available(self) -> bool:
        return self.estimator is not None and self.metadata is not None

    @property
    def model_version(self) -> str | None:
        return str(self.metadata["modelVersion"]) if self.metadata else None

    def load(self) -> bool:
        self.estimator = None
        self.metadata = None
        self.unavailable = None
        if not self.enabled:
            self.unavailable = ModelUnavailableError(
                "MODEL_DISABLED", "Risk model is disabled"
            )
            return False
        try:
            metadata = load_metadata(self.metadata_path)
            verify_artifact(self.artifact_path, metadata)
            if metadata["featureSchemaVersion"] != FEATURE_SCHEMA_VERSION:
                raise ModelUnavailableError(
                    "FEATURE_SCHEMA_MISMATCH", "Risk model feature schema is not supported"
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
                    "Risk artifact version does not match its metadata",
                )
            if tuple(artifact.get("feature_names", ())) != FEATURE_NAMES:
                raise ModelUnavailableError(
                    "FEATURE_SCHEMA_MISMATCH",
                    "Risk artifact feature order is not supported",
                )
            estimator = artifact.get("model")
            if estimator is None or not hasattr(estimator, "score_samples"):
                raise ModelUnavailableError(
                    "ARTIFACT_INVALID", "Risk artifact has no anomaly estimator"
                )
            self.estimator = estimator
            self.account_stats = artifact.get("account_stats", {})
            self.global_stats = artifact.get("global_stats", {"mean": 1.0, "std": 1.0})
            self.threshold = float(artifact["anomaly_threshold"])
            self.score_low = float(artifact["score_low"])
            self.score_high = float(artifact["score_high"])
            self.metadata = metadata
            logger.info("Loaded risk model version %s", self.model_version)
            return True
        except ModelUnavailableError as exc:
            self.unavailable = exc
            logger.warning("Risk model unavailable: %s - %s", exc.code, exc.message)
            return False
        except Exception:
            self.unavailable = ModelUnavailableError(
                "ARTIFACT_INVALID", "Risk artifact could not be loaded"
            )
            logger.exception("Risk model could not be loaded")
            return False

    def unload(self) -> None:
        self.estimator = None
        self.metadata = None

    def predict(self, transaction) -> dict:
        if not self.is_available:
            raise self.unavailable or ModelUnavailableError(
                "MODEL_NOT_LOADED", "Risk model has not been loaded"
            )
        try:
            raw_score = float(
                self.estimator.score_samples(
                    [feature_vector(transaction, self.account_stats, self.global_stats)]
                )[0]
            )
        except Exception as exc:
            raise ModelUnavailableError(
                "PREDICTION_FAILED", "Risk model prediction failed"
            ) from exc
        denominator = max(self.score_high - self.score_low, 1e-9)
        risk_score = max(
            0.0,
            min(100.0, 100.0 * (self.score_high - raw_score) / denominator),
        )
        if risk_score >= 70:
            level = "HIGH"
        elif risk_score >= 40:
            level = "MEDIUM"
        else:
            level = "LOW"
        is_anomaly = raw_score < self.threshold
        return {
            "risk_score": round(risk_score, 2),
            "risk_level": level,
            "reasons": ["ML_ANOMALY"] if is_anomaly else [],
            "anomaly_score": round(raw_score, 6),
            "is_anomaly": is_anomaly,
            "prediction_source": PredictionSource.ML_MODEL.value,
            "model_version": self.model_version,
            "fallback_reason": None,
        }


_predictor = RiskPredictor(
    enabled=settings.risk_model_enabled,
    artifact_path=settings.risk_model_path,
    metadata_path=settings.risk_model_metadata_path,
)


def get_risk_predictor() -> RiskPredictor:
    return _predictor
