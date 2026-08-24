# ML Architecture Decision

Status: Implemented for `matching-v1-bootstrap` and `anomaly-v1`

This document defines the implemented upgrade of the FastAPI application from
rule-only scoring to trained-model inference. The source package includes the
training data pipeline, serialized artifacts, metadata/checksums, runtime
loaders, persistence audit, user feedback labels, and rule fallback.

## 1. Constraints

- Keep the current React frontend, FastAPI backend, SQLAlchemy models, OCR,
  imports, reconciliation workflow, and Confirm/Reject endpoints.
- Train models only from explicit training commands. API startup must never
  train or retrain a model.
- Use exactly the same feature-building code for training and inference.
- Load a serialized model once during application startup.
- Preserve the current rule matcher and risk rules as a documented fallback.
- Never expose rule scores as ML probabilities.
- Never treat generated negative pairs as real user feedback.
- Do not retrain immediately after Confirm or Reject.

## 2. Deployment decision

The backend is already Python, so v1 will run inference inside the existing
`ai-service` process. A separate ML microservice or ONNX boundary is not needed
for the first version.

There are two execution paths:

### Offline training path

```text
Source datasets
  -> validation and normalization
  -> pair/candidate construction
  -> shared feature builder
  -> train/validation/test evaluation
  -> model selection and probability calibration
  -> model artifact + immutable metadata + evaluation report
```

### Online inference path

```text
Invoice + Transaction
  -> shared feature builder
  -> loaded model.predict_proba()
  -> probability thresholds
  -> MATCHED / SUGGESTED / UNMATCHED
  -> prediction audit record
  -> Confirm / Reject
  -> feedback record for future offline retraining
```

If model loading or inference fails, the online path uses the existing
rule-based matcher and records `RULE_FALLBACK` plus the failure reason.

## 3. Planned package ownership

The implementation includes these packages:

```text
ai-service/
  app/
    ml/
      common/
        contracts.py          # prediction source and common result contracts
        artifact.py           # safe artifact/metadata loading
      matching/
        features.py           # one shared training/inference feature builder
        inference.py          # model facade with rule fallback
      risk/
        features.py           # historical transaction feature builder
        inference.py          # anomaly model facade with rule fallback
  training/
    build_matching_dataset.py
    train_matching.py
    train_anomaly.py
    evaluate.py
  models/
    matching/
    risk/
  reports/
  datasets/
    bootstrap/
    training/
    feedback/
```

Existing modules retain these responsibilities:

| Current module | Responsibility after ML integration |
| --- | --- |
| `app/ai/matcher.py` | Rule-based matching implementation and fallback |
| `app/ai/risk_detector.py` | Rule-based risk implementation and fallback |
| `app/api/matching.py` | Batch orchestration and persistence, not feature math |
| `app/api/invoice.py` | Save invoice and request matching through the facade |
| `app/api/reconciliation.py` | Read predictions and persist human review |
| `app/database/models.py` | Business entities, prediction audit, and feedback |
| `app/main.py` | Load/unload model services once through application lifespan |

The legacy Pandas pipeline under `app/reconciliation/` remains available for
data migration/reference until its behavior is covered by the shared feature
tests. It must not become a second online inference implementation.

## 4. Matching model contract

### Input

The matching predictor receives one invoice and one transaction using fields
that already exist in the database:

```text
Invoice:
  id
  invoice_number
  invoice_date
  amount
  party_name
  supplier
  description

Transaction:
  id
  transaction_date
  amount
  description
  reference
```

### Shared feature groups

- absolute and relative amount difference;
- amount ratio and exact-amount indicator;
- absolute date distance, same day/week/month indicators;
- invoice-number exact/partial/reference indicators;
- party/supplier and transaction-text similarity;
- general invoice/transaction text similarity;
- explicit missing-value indicators.

The feature builder returns only deterministic numeric values with a stable,
versioned column order. It must not query the database or inspect labels.

### Output

```text
probability: float in [0, 1]
status: MATCHED | SUGGESTED | UNMATCHED
prediction_source: ML_MODEL | RULE_FALLBACK
model_version: string or null
fallback_reason: string or null
feature_evidence: mapping of explainable business features
```

The API continues returning the existing `score` field for compatibility,
where `score = probability * 100` for ML predictions. New fields are additive:

```json
{
  "score": 92.3,
  "probability": 0.923,
  "status": "MATCHED",
  "predictionSource": "ML_MODEL",
  "modelVersion": "matching-v1-bootstrap",
  "fallbackReason": null
}
```

For a fallback result, `score` remains the rule score, `probability` is null,
and `predictionSource` is `RULE_FALLBACK`. This prevents a rule score from
being presented as model confidence.

## 5. Matching thresholds

The model emits a probability in `[0, 1]` while the legacy rule matcher emits a
score in `[0, 100]`. They use separately named configuration values so their
units cannot be mixed.

Implemented model settings:

```text
MATCHING_MODEL_ENABLED
MATCHING_MODEL_PATH
MATCHING_MODEL_METADATA_PATH
MATCHING_MODEL_MATCHED_THRESHOLD       # default bootstrap value: 0.80
MATCHING_MODEL_SUGGESTED_THRESHOLD     # default bootstrap value: 0.50
```

Existing rule settings stay unchanged:

```text
MATCHING_MATCHED_THRESHOLD             # [0, 100]
MATCHING_SUGGESTED_THRESHOLD           # [0, 100]
```

The bootstrap policy thresholds are `0.80` and `0.50`; both are recorded in
metadata and can be overridden through environment configuration without
mixing them with the legacy `[0, 100]` rule thresholds.

## 6. Training data policy

The generated bootstrap matching dataset uses:

- 1,980 explicit positive pairs from `ground_truth.csv`;
- up to four hard generated negatives per positive pair;
- `data_source=GROUND_TRUTH` for supplied pairs;
- `data_source=GENERATED_NEGATIVE` for constructed pairs.

Data is split by `invoice_id` before negative generation. No invoice may occur
in more than one of train, validation, or test. Generated negatives are not
accepted as production ground truth.

Confirm/Reject records become the real feedback dataset:

```text
Confirm -> final_label = 1
Reject  -> final_label = 0
```

Retraining is an offline operation after an explicit minimum feedback count or
an approved schedule. A trained candidate cannot replace the active artifact
until it passes evaluation gates.

## 7. Model artifact contract

The matching artifact contains the full preprocessing and estimator pipeline:

```text
models/matching/matching-v1-bootstrap.joblib
models/matching/matching-v1-bootstrap.metadata.json
reports/matching-v1-bootstrap.evaluation.json
```

Required metadata:

```text
artifact_sha256
model_version
dataset_version
feature_schema_version
trained_at
library_versions
train/validation/test record counts
positive/negative counts by split
probability thresholds
accuracy, precision, recall, F1, ROC-AUC, PR-AUC
confusion matrix
```

The loader rejects missing metadata, incompatible feature schema versions,
invalid thresholds, or an artifact hash mismatch. A rejected artifact causes a
rule fallback; it must not stop the reconciliation API from starting.

## 8. Persistence decision

Two additive tables will preserve existing reconciliation data and avoid
overloading business status fields.

### `model_predictions`

Stores one prediction snapshot used for a reconciliation decision:

```text
id
reconciliation_id
probability
predicted_status
prediction_source
model_version
feature_schema_version
feature_snapshot
fallback_reason
created_date
```

### `matching_feedback`

Stores immutable user-review events:

```text
id
reconciliation_id
invoice_id
transaction_id
predicted_status
probability
final_label
prediction_source
model_version
reviewed_date
```

These are new tables, so existing Invoice, Transaction, and ReconciliationResult
rows are not destructively migrated.

## 9. Risk model boundary

The first risk model is an offline-trained IsolationForest loaded by the API.
It uses only attributes available from current transactions plus statistics
learned from the training set:

- log amount;
- account-relative amount statistics;
- hour, day of week, and night indicator;
- credit/debit indicator;
- log balance when balance data is present.

The 50,000-row transaction dataset is normalized and split chronologically.
The 5,000-row labeled fraud dataset is retained as a separate research dataset.
Its elapsed `Time` and harmonized `TransactionType` fields are not equivalent
to the live database contract, so it is deliberately not presented as the
deployed anomaly model or mixed into its score.

The existing risk rules remain the fallback and must be identified as
`RULE_FALLBACK`, never as an AI score.

## 10. Runtime failure policy

| Failure | Required behavior |
| --- | --- |
| Model disabled | Use rule fallback and record `MODEL_DISABLED` |
| Artifact missing | Use rule fallback and record `ARTIFACT_NOT_FOUND` |
| Metadata invalid | Use rule fallback and record `METADATA_INVALID` |
| Feature schema mismatch | Use rule fallback and record `FEATURE_SCHEMA_MISMATCH` |
| Prediction exception | Log the exception, use rule fallback, keep API available |
| Invalid probability | Reject the model result and use rule fallback |

Logs include reconciliation identifiers, prediction source, model version, and
fallback code, but must not write raw uploaded images or full sensitive payment
content.

## 11. Frontend boundary

The frontend consumes backend fields and never computes a score or status.

- `ML_MODEL`: show "Match probability" and model version.
- `RULE_FALLBACK`: show "Fallback matching" and no ML probability.
- Existing Confirm/Reject behavior remains unchanged.
- Existing API fields remain supported; new fields are optional during rollout.

## 12. Acceptance gates

An ML phase is not complete merely because an artifact file exists. Completion
requires all of the following:

1. reproducible dataset build with a validation report;
2. group-safe or chronological data split without leakage;
3. real evaluation metrics written by the training run;
4. serialized preprocessing and model artifact;
5. successful API inference using the saved artifact;
6. tested rule fallback for unavailable/invalid artifacts;
7. persisted model version, probability, prediction source, and feedback;
8. frontend display driven entirely by the API contract;
9. regression tests for current reconciliation behavior.

## 13. Implementation sequence

1. Architecture decision (this document).
2. Package scaffolding, configuration, and common contracts.
3. Bootstrap data import, validation, and matching-pair generation.
4. Shared matching feature engineering and tests.
5. Matching model training, comparison, calibration, and evaluation.
6. Artifact loader and backend matching integration with fallback.
7. Prediction/feedback persistence and Confirm/Reject integration.
8. Frontend contract and display updates.
9. Risk dataset normalization, feature engineering, training, and API integration.
10. Full build, test, and reproducibility verification.
