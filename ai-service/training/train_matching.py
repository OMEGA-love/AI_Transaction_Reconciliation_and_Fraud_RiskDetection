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
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.matching.features import FEATURE_NAMES, FEATURE_SCHEMA_VERSION, feature_vector


DEFAULT_DATASET = Path("datasets/training/matching_pairs.csv")
DEFAULT_ARTIFACT = Path("models/matching/matching-v1-bootstrap.joblib")
DEFAULT_METADATA = Path("models/matching/matching-v1-bootstrap.metadata.json")
DEFAULT_REPORT = Path("reports/matching-v1-bootstrap.evaluation.json")


def entities(row) -> tuple[dict, dict]:
    invoice = {
        "invoice_number": row.invoice_number,
        "invoice_date": row.invoice_date,
        "amount": row.invoice_amount,
        "party_name": row.invoice_party_name,
        "supplier": None,
        "description": row.invoice_description,
    }
    transaction = {
        "transaction_date": row.transaction_date,
        "amount": row.transaction_amount,
        "description": row.transaction_description,
        "reference": row.transaction_reference,
    }
    return invoice, transaction


def matrix(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    vectors = []
    for row in frame.itertuples(index=False):
        invoice, transaction = entities(row)
        vectors.append(feature_vector(invoice, transaction))
    return np.asarray(vectors, dtype=float), frame["label"].astype(int).to_numpy()


def metrics(y_true: np.ndarray, probability: np.ndarray) -> dict:
    prediction = (probability >= 0.5).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y_true, prediction)), 6),
        "precision": round(float(precision_score(y_true, prediction, zero_division=0)), 6),
        "recall": round(float(recall_score(y_true, prediction, zero_division=0)), 6),
        "f1": round(float(f1_score(y_true, prediction, zero_division=0)), 6),
        "rocAuc": round(float(roc_auc_score(y_true, probability)), 6),
        "prAuc": round(float(average_precision_score(y_true, probability)), 6),
        "brierScore": round(float(brier_score_loss(y_true, probability)), 6),
        "confusionMatrix": confusion_matrix(y_true, prediction).astype(int).tolist(),
    }


def positive_probability(model, values: np.ndarray) -> np.ndarray:
    classes = list(model.classes_)
    return model.predict_proba(values)[:, classes.index(1)]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def train(
    dataset_path: Path,
    artifact_path: Path,
    metadata_path: Path,
    report_path: Path,
    model_version: str,
) -> dict:
    frame = pd.read_csv(dataset_path)
    required_splits = {"train", "validation", "test"}
    if set(frame["split"].unique()) != required_splits:
        raise ValueError("Matching dataset must contain train, validation, and test splits")
    if frame.duplicated(["invoice_id", "transaction_id"]).any():
        raise ValueError("Matching pair identifiers must be unique")
    split_invoice_sets = {
        split: set(group["invoice_id"].astype(str))
        for split, group in frame.groupby("split")
    }
    if any(
        split_invoice_sets[left] & split_invoice_sets[right]
        for left, right in (("train", "validation"), ("train", "test"), ("validation", "test"))
    ):
        raise ValueError("Invoice identifiers leaked across matching splits")

    matrices = {}
    for split in ("train", "validation", "test"):
        matrices[split] = matrix(frame[frame["split"] == split])
    train_x, train_y = matrices["train"]
    validation_x, validation_y = matrices["validation"]
    test_x, test_y = matrices["test"]

    candidates = {
        "logistic_regression": Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    LogisticRegression(
                        max_iter=3000, class_weight="balanced", random_state=42
                    ),
                ),
            ]
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_iter=250,
            learning_rate=0.06,
            max_leaf_nodes=31,
            l2_regularization=0.1,
            class_weight="balanced",
            random_state=42,
        ),
    }
    candidate_metrics: dict[str, dict] = {}
    fitted_candidates = {}
    for name, candidate in candidates.items():
        fitted = clone(candidate).fit(train_x, train_y)
        probability = positive_probability(fitted, validation_x)
        candidate_metrics[name] = metrics(validation_y, probability)
        fitted_candidates[name] = fitted

    selected_name = max(
        candidate_metrics,
        key=lambda name: (
            candidate_metrics[name]["f1"],
            candidate_metrics[name]["prAuc"],
            candidate_metrics[name]["precision"],
        ),
    )
    combined_x = np.concatenate([train_x, validation_x])
    combined_y = np.concatenate([train_y, validation_y])
    calibrated = CalibratedClassifierCV(
        estimator=clone(candidates[selected_name]), method="sigmoid", cv=3
    ).fit(combined_x, combined_y)
    test_probability = positive_probability(calibrated, test_x)
    test_metrics = metrics(test_y, test_probability)

    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": calibrated,
        "model_version": model_version,
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "feature_names": FEATURE_NAMES,
    }
    joblib.dump(artifact, artifact_path, compress=3)
    artifact_hash = sha256(artifact_path)

    split_counts = {
        split: {
            "records": int(len(group)),
            "positive": int((group["label"] == 1).sum()),
            "negative": int((group["label"] == 0).sum()),
            "uniqueInvoices": int(group["invoice_id"].nunique()),
        }
        for split, group in frame.groupby("split")
    }
    trained_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "modelVersion": model_version,
        "datasetVersion": "matching-bootstrap-2026-08",
        "featureSchemaVersion": FEATURE_SCHEMA_VERSION,
        "artifactSha256": artifact_hash,
        "trainedAt": trained_at,
        "selectedEstimator": selected_name,
        "matchedThreshold": 0.80,
        "suggestedThreshold": 0.50,
        "splitCounts": split_counts,
        "testMetrics": test_metrics,
        "libraryVersions": {
            "python": platform.python_version(),
            "scikitLearn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
        "limitations": [
            "Bootstrap negative labels are generated",
            "Invoice fields are payment-ground-truth proxies",
            "Synthetic text often contains the invoice identifier explicitly",
        ],
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = {
        **metadata,
        "artifact": str(artifact_path),
        "metadata": str(metadata_path),
        "candidateValidationMetrics": candidate_metrics,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the bootstrap matching model")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--artifact", type=Path, default=DEFAULT_ARTIFACT)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--model-version", default="matching-v1-bootstrap")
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
