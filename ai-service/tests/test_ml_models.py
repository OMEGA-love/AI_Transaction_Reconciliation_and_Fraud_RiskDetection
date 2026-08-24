from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ml.common.contracts import ModelUnavailableError
from app.ml.matching.features import FEATURE_NAMES, build_pair_features
from app.ml.matching.inference import MatchingPredictor
from app.ml.risk.inference import RiskPredictor


SERVICE_ROOT = Path(__file__).resolve().parents[1]


def entities():
    invoice = SimpleNamespace(
        id="invoice-1",
        amount=14_500_000,
        invoice_date=datetime(2026, 8, 5),
        invoice_number="INV001",
        party_name="ACME",
        supplier=None,
        description="INV001 ACME",
    )
    transaction = SimpleNamespace(
        id="transaction-1",
        amount=14_500_000,
        transaction_date=datetime(2026, 8, 5),
        description="Thanh toan INV001 ACME",
        reference="INV001",
        bank_account_id="ACC001",
        balance_after=100_000_000,
        transaction_type="debit",
    )
    return invoice, transaction


def test_shared_matching_features_are_complete_and_deterministic():
    invoice, transaction = entities()
    first = build_pair_features(invoice, transaction)
    second = build_pair_features(invoice, transaction)
    assert first == second
    assert tuple(first) == FEATURE_NAMES
    assert first["amount_exact_match"] == 1
    assert first["invoice_number_in_text"] == 1


def test_serialized_matching_model_loads_and_predicts_probability():
    predictor = MatchingPredictor(
        enabled=True,
        artifact_path=SERVICE_ROOT / "models/matching/matching-v1-bootstrap.joblib",
        metadata_path=SERVICE_ROOT / "models/matching/matching-v1-bootstrap.metadata.json",
        matched_threshold=0.8,
        suggested_threshold=0.5,
    )
    assert predictor.load() is True
    invoice, transaction = entities()
    result = predictor.predict(invoice, transaction)
    assert result["prediction_source"] == "ML_MODEL"
    assert result["model_version"] == "matching-v1-bootstrap"
    assert 0 <= result["probability"] <= 1
    assert result["status"] == "MATCHED"


def test_missing_matching_artifact_is_explicitly_unavailable(tmp_path):
    predictor = MatchingPredictor(
        enabled=True,
        artifact_path=tmp_path / "missing.joblib",
        metadata_path=tmp_path / "missing.json",
        matched_threshold=0.8,
        suggested_threshold=0.5,
    )
    assert predictor.load() is False
    invoice, transaction = entities()
    with pytest.raises(ModelUnavailableError):
        predictor.predict(invoice, transaction)


def test_serialized_risk_model_loads_and_returns_anomaly_contract():
    predictor = RiskPredictor(
        enabled=True,
        artifact_path=SERVICE_ROOT / "models/risk/anomaly-v1.joblib",
        metadata_path=SERVICE_ROOT / "models/risk/anomaly-v1.metadata.json",
    )
    assert predictor.load() is True
    _, transaction = entities()
    result = predictor.predict(transaction)
    assert result["prediction_source"] == "ML_MODEL"
    assert result["model_version"] == "anomaly-v1"
    assert 0 <= result["risk_score"] <= 100
    assert isinstance(result["is_anomaly"], bool)
