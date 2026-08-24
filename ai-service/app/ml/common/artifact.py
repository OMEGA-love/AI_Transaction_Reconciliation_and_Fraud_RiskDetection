import hashlib
import json
from pathlib import Path

from .contracts import ModelUnavailableError


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_metadata(path: Path) -> dict:
    if not path.is_file():
        raise ModelUnavailableError(
            "METADATA_NOT_FOUND", f"Model metadata was not found at {path}"
        )
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelUnavailableError(
            "METADATA_INVALID", "Model metadata is not valid JSON"
        ) from exc
    required = {
        "modelVersion",
        "featureSchemaVersion",
        "artifactSha256",
        "trainedAt",
    }
    missing = sorted(required - set(metadata))
    if missing:
        raise ModelUnavailableError(
            "METADATA_INVALID",
            f"Model metadata is missing fields: {', '.join(missing)}",
        )
    return metadata


def verify_artifact(path: Path, metadata: dict) -> None:
    if not path.is_file():
        raise ModelUnavailableError(
            "ARTIFACT_NOT_FOUND", f"Model artifact was not found at {path}"
        )
    expected = str(metadata.get("artifactSha256") or "").lower()
    actual = sha256_file(path)
    if not expected or actual != expected:
        raise ModelUnavailableError(
            "ARTIFACT_HASH_MISMATCH",
            "Model artifact checksum does not match its metadata",
        )
