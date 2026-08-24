import uuid
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.database.connection import Base, SessionLocal, engine
from app.database.models import (
    Invoice,
    MatchingFeedback,
    ModelPrediction,
    ReconciliationResult,
    Transaction,
)
from app.main import app


def seed_reconciliation() -> str:
    db = SessionLocal()
    try:
        transaction = Transaction(
            id=str(uuid.uuid4()),
            transaction_date=datetime(2026, 8, 23),
            description="Thanh toan INV-001",
            reference="INV-001",
            amount=1000,
            is_reconciled=False,
        )
        invoice = Invoice(
            id=str(uuid.uuid4()),
            invoice_number="INV-001",
            invoice_date=datetime(2026, 8, 23),
            amount=1000,
            is_reconciled=False,
        )
        result = ReconciliationResult(
            id=str(uuid.uuid4()),
            transaction_id=transaction.id,
            invoice_id=invoice.id,
            score=75,
            status="SUGGESTED",
            review_status="PENDING",
        )
        db.add_all([transaction, invoice, result])
        db.commit()
        return result.id
    finally:
        db.close()


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_list_contract_and_query_count_has_no_n_plus_one():
    seed_reconciliation()
    select_count = 0

    def count_selects(_connection, _cursor, statement, _parameters, _context, _many):
        nonlocal select_count
        if statement.lstrip().upper().startswith("SELECT"):
            select_count += 1

    event.listen(engine, "before_cursor_execute", count_selects)
    try:
        with TestClient(app) as client:
            response = client.get("/api/reconciliation?page=1&pageSize=20")
    finally:
        event.remove(engine, "before_cursor_execute", count_selects)

    assert response.status_code == 200
    assert response.json().keys() == {"items", "total", "page", "pageSize"}
    assert response.json()["items"][0]["invoiceNumber"] == "INV-001"
    assert select_count <= 2


def test_confirm_and_reject_persist_business_state():
    result_id = seed_reconciliation()
    with TestClient(app) as client:
        confirmed = client.post(f"/api/reconciliation/{result_id}/confirm")
        assert confirmed.status_code == 200
        assert confirmed.json()["status"] == "MATCHED"
        assert confirmed.json()["reviewStatus"] == "CONFIRMED"
        assert confirmed.json()["transactionReconciled"] is True
        assert confirmed.json()["invoiceReconciled"] is True

        rejected = client.post(f"/api/reconciliation/{result_id}/reject")
        assert rejected.status_code == 200
        assert rejected.json()["status"] == "UNMATCHED"
        assert rejected.json()["reviewStatus"] == "REJECTED"
        assert rejected.json()["transactionReconciled"] is False
        assert rejected.json()["invoiceReconciled"] is False

    db = SessionLocal()
    try:
        stored = db.query(ReconciliationResult).filter_by(id=result_id).one()
        assert stored.status == "UNMATCHED"
        assert stored.review_status == "REJECTED"
        assert stored.transaction.is_reconciled is False
        assert stored.invoice.is_reconciled is False
        feedback = (
            db.query(MatchingFeedback)
            .filter_by(reconciliation_id=result_id)
            .order_by(MatchingFeedback.reviewed_date)
            .all()
        )
        assert [entry.final_label for entry in feedback] == [True, False]
    finally:
        db.close()


def test_matching_run_persists_model_prediction_audit():
    result_id = seed_reconciliation()
    with TestClient(app) as client:
        response = client.post("/api/matching/run")
        assert response.status_code == 200

    db = SessionLocal()
    try:
        prediction = (
            db.query(ModelPrediction)
            .filter_by(reconciliation_id=result_id)
            .one()
        )
        assert prediction.prediction_source in {"ML_MODEL", "RULE_FALLBACK"}
        assert prediction.predicted_status in {"MATCHED", "SUGGESTED", "UNMATCHED"}
        if prediction.prediction_source == "ML_MODEL":
            assert prediction.model_version == "matching-v1-bootstrap"
            assert prediction.probability is not None
    finally:
        db.close()
