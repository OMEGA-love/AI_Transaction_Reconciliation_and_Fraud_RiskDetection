import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler
from sklearn.pipeline import Pipeline

from app.ml.risk.features import (
    FEATURE_NAMES,
    FEATURE_SCHEMA_VERSION,
    account_statistics,
    feature_vector,
)


DEFAULT_DATASET = Path("datasets/bootstrap/bank_transactions_data_2_augmented_clean_2.csv")
DEFAULT_ARTIFACT = Path("models/risk/anomaly-v1.joblib")
DEFAULT_METADATA = Path("models/risk/anomaly-v1.metadata.json")
DEFAULT_REPORT = Path("reports/anomaly-v1.evaluation.json")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize(frame: pd.DataFrame) -> pd.DataFrame:
    renamed = frame.rename(
        columns={
            "TransactionID": "id",
            "AccountID": "bank_account_id",
            "TransactionAmount": "amount",
            "TransactionDate": "transaction_date",
            "TransactionType": "transaction_type",
            "AccountBalance": "balance_after",
        }
    )
    required = {
        "id",
        "bank_account_id",
        "amount",
        "transaction_date",
        "transaction_type",
        "balance_after",
    }
    missing = required - set(renamed.columns)
    if missing:
        raise ValueError(f"Risk dataset is missing columns: {', '.join(sorted(missing))}")
    normalized = renamed[list(required)].copy()
    normalized["transaction_date"] = pd.to_datetime(
        normalized["transaction_date"], format="mixed", errors="coerce"
    )
    normalized["amount"] = pd.to_numeric(normalized["amount"], errors="coerce")
    normalized["balance_after"] = pd.to_numeric(
        normalized["balance_after"], errors="coerce"
    )
    normalized = normalized.dropna(
        subset=["id", "bank_account_id", "amount", "transaction_date"]
    )
    normalized = normalized[
        (normalized["amount"] > 0) & (normalized["balance_after"] >= 0)
    ]
    normalized = normalized.drop_duplicates(subset=["id"]).sort_values(
        ["transaction_date", "id"]
    )
    return normalized.reset_index(drop=True)


def records(frame: pd.DataFrame) -> list[dict]:
    return frame.to_dict(orient="records")


def matrix(frame: pd.DataFrame, account_stats: dict, global_stats: dict) -> np.ndarray:
    return np.asarray(
        [feature_vector(row, account_stats, global_stats) for row in records(frame)],
        dtype=float,
    )


def score_summary(scores: np.ndarray, threshold: float) -> dict:
    return {
        "records": int(len(scores)),
        "anomalyCount": int((scores < threshold).sum()),
        "anomalyRate": round(float((scores < threshold).mean()), 6),
        "scoreQuantiles": {
            "q01": round(float(np.quantile(scores, 0.01)), 6),
            "q05": round(float(np.quantile(scores, 0.05)), 6),
            "q50": round(float(np.quantile(scores, 0.50)), 6),
            "q95": round(float(np.quantile(scores, 0.95)), 6),
            "q99": round(float(np.quantile(scores, 0.99)), 6),
        },
    }


def train(
    dataset_path: Path,
    artifact_path: Path,
    metadata_path: Path,
    report_path: Path,
    model_version: str,
) -> dict:
    source = pd.read_csv(dataset_path)
    frame = normalize(source)
    if len(frame) < 1000:
        raise ValueError("Risk training requires at least 1,000 valid transactions")
    train_end = int(len(frame) * 0.70)
    validation_end = train_end + int(len(frame) * 0.15)
    train_frame = frame.iloc[:train_end]
    validation_frame = frame.iloc[train_end:validation_end]
    test_frame = frame.iloc[validation_end:]

    account_stats, global_stats = account_statistics(records(train_frame))
    train_x = matrix(train_frame, account_stats, global_stats)
    validation_x = matrix(validation_frame, account_stats, global_stats)
    test_x = matrix(test_frame, account_stats, global_stats)

    estimator = Pipeline(
        [
            ("scale", RobustScaler()),
            (
                "model",
                IsolationForest(
                    n_estimators=300,
                    contamination="auto",
                    max_samples="auto",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    ).fit(train_x)
    train_scores = estimator.score_samples(train_x)
    validation_scores = estimator.score_samples(validation_x)
    test_scores = estimator.score_samples(test_x)

    anomaly_threshold = float(np.quantile(validation_scores, 0.05))
    score_low = float(np.quantile(validation_scores, 0.01))
    score_high = float(np.quantile(validation_scores, 0.95))
    artifact = {
        "model": estimator,
        "model_version": model_version,
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "feature_names": FEATURE_NAMES,
        "account_stats": account_stats,
        "global_stats": global_stats,
        "anomaly_threshold": anomaly_threshold,
        "score_low": score_low,
        "score_high": score_high,
    }
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, artifact_path, compress=3)
    artifact_hash = sha256(artifact_path)

    trained_at = datetime.now(timezone.utc).isoformat()
    evaluation = {
        "train": score_summary(train_scores, anomaly_threshold),
        "validation": score_summary(validation_scores, anomaly_threshold),
        "test": score_summary(test_scores, anomaly_threshold),
    }
    metadata = {
        "modelVersion": model_version,
        "datasetVersion": "bank-transactions-50000-augmented",
        "featureSchemaVersion": FEATURE_SCHEMA_VERSION,
        "artifactSha256": artifact_hash,
        "trainedAt": trained_at,
        "anomalyThreshold": round(anomaly_threshold, 8),
        "scoreLow": round(score_low, 8),
        "scoreHigh": round(score_high, 8),
        "sourceRecords": int(len(source)),
        "validRecords": int(len(frame)),
        "accountCount": int(frame["bank_account_id"].nunique()),
        "splitCounts": {
            "train": int(len(train_frame)),
            "validation": int(len(validation_frame)),
            "test": int(len(test_frame)),
        },
        "evaluation": evaluation,
        "libraryVersions": {
            "python": platform.python_version(),
            "scikitLearn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
        "limitations": [
            "The training dataset is augmented and has no reviewed anomaly labels",
            "The five-percent validation quantile is an operational bootstrap threshold",
            "Anomaly rate is not equivalent to a fraud rate",
        ],
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = {**metadata, "artifact": str(artifact_path), "metadata": str(metadata_path)}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the anomaly model")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--artifact", type=Path, default=DEFAULT_ARTIFACT)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--model-version", default="anomaly-v1")
    arguments = parser.parse_args()
    report = train(
        arguments.dataset,
        arguments.artifact,
        arguments.metadata,
        arguments.report,
        arguments.model_version,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
