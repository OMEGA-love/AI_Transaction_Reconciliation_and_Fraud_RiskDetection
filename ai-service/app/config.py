import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # Configuration still works through process environment variables.
    def load_dotenv() -> bool:
        return False


load_dotenv()


def _csv_setting(name: str) -> tuple[str, ...]:
    raw = os.getenv(name, "")
    return tuple(value.strip().rstrip("/") for value in raw.split(",") if value.strip())


def _positive_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if value <= 0:
        raise RuntimeError(f"{name} must be greater than zero")
    return value


def _score(name: str, default: float) -> float:
    raw = os.getenv(name)
    try:
        value = float(raw) if raw is not None else default
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number") from exc
    if not 0 <= value <= 100:
        raise RuntimeError(f"{name} must be between 0 and 100")
    return value


def _probability(name: str, default: float) -> float:
    raw = os.getenv(name)
    try:
        value = float(raw) if raw is not None else default
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number") from exc
    if not 0 <= value <= 1:
        raise RuntimeError(f"{name} must be between 0 and 1")
    return value


def _boolean(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise RuntimeError(f"{name} must be a boolean")


def _path_setting(name: str, default: str) -> Path:
    return Path(os.getenv(name, default)).expanduser().resolve()


@dataclass(frozen=True)
class Settings:
    database_url: str
    cors_origins: tuple[str, ...]
    matched_threshold: float
    suggested_threshold: float
    spreadsheet_upload_bytes: int
    image_upload_bytes: int
    image_max_pixels: int
    import_max_rows: int
    upload_directory: Path
    matching_model_enabled: bool
    matching_model_path: Path
    matching_model_metadata_path: Path
    matching_model_matched_threshold: float
    matching_model_suggested_threshold: float
    risk_model_enabled: bool
    risk_model_path: Path
    risk_model_metadata_path: Path


def load_settings() -> Settings:
    matched_threshold = _score("MATCHING_MATCHED_THRESHOLD", 80.0)
    suggested_threshold = _score("MATCHING_SUGGESTED_THRESHOLD", 50.0)
    if suggested_threshold >= matched_threshold:
        raise RuntimeError(
            "MATCHING_SUGGESTED_THRESHOLD must be lower than MATCHING_MATCHED_THRESHOLD"
        )

    model_matched_threshold = _probability(
        "MATCHING_MODEL_MATCHED_THRESHOLD", 0.80
    )
    model_suggested_threshold = _probability(
        "MATCHING_MODEL_SUGGESTED_THRESHOLD", 0.50
    )
    if model_suggested_threshold >= model_matched_threshold:
        raise RuntimeError(
            "MATCHING_MODEL_SUGGESTED_THRESHOLD must be lower than "
            "MATCHING_MODEL_MATCHED_THRESHOLD"
        )

    upload_max_bytes = _positive_int("UPLOAD_MAX_SIZE_MB", 10) * 1024 * 1024

    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./ai_reconciliation.db"),
        cors_origins=_csv_setting("CORS_ORIGINS"),
        matched_threshold=matched_threshold,
        suggested_threshold=suggested_threshold,
        spreadsheet_upload_bytes=upload_max_bytes,
        image_upload_bytes=upload_max_bytes,
        image_max_pixels=_positive_int("IMAGE_MAX_PIXELS", 25000000),
        import_max_rows=_positive_int("IMPORT_MAX_ROWS", 10000),
        upload_directory=Path(os.getenv("UPLOAD_DIRECTORY", "uploads")).resolve(),
        matching_model_enabled=_boolean("MATCHING_MODEL_ENABLED", True),
        matching_model_path=_path_setting(
            "MATCHING_MODEL_PATH",
            "models/matching/matching-v1-bootstrap.joblib",
        ),
        matching_model_metadata_path=_path_setting(
            "MATCHING_MODEL_METADATA_PATH",
            "models/matching/matching-v1-bootstrap.metadata.json",
        ),
        matching_model_matched_threshold=model_matched_threshold,
        matching_model_suggested_threshold=model_suggested_threshold,
        risk_model_enabled=_boolean("RISK_MODEL_ENABLED", True),
        risk_model_path=_path_setting(
            "RISK_MODEL_PATH", "models/risk/anomaly-v1.joblib"
        ),
        risk_model_metadata_path=_path_setting(
            "RISK_MODEL_METADATA_PATH", "models/risk/anomaly-v1.metadata.json"
        ),
    )


settings = load_settings()
