from datetime import datetime
from types import SimpleNamespace

from app.ai.matcher import match_transaction
from app.reconciliation.status import ReconciliationStatus, classify_score


def test_threshold_boundaries():
    assert classify_score(80) == ReconciliationStatus.MATCHED
    assert classify_score(79.99) == ReconciliationStatus.SUGGESTED
    assert classify_score(50) == ReconciliationStatus.SUGGESTED
    assert classify_score(49.99) == ReconciliationStatus.UNMATCHED


def test_matcher_returns_all_three_business_states():
    transaction = SimpleNamespace(
        id="tx-1",
        amount=100,
        transaction_date=datetime(2026, 8, 23),
        description="Thanh toan HD001",
        reference="HD001",
    )
    matched_invoice = SimpleNamespace(
        id="inv-1",
        amount=100,
        invoice_date=datetime(2026, 8, 23),
        invoice_number="HD001",
        party_name=None,
        supplier=None,
        description=None,
    )
    suggested_invoice = SimpleNamespace(
        id="inv-2",
        amount=100,
        invoice_date=None,
        invoice_number="OTHER",
        party_name=None,
        supplier=None,
        description=None,
    )
    unmatched_invoice = SimpleNamespace(
        id="inv-3",
        amount=1000,
        invoice_date=datetime(2026, 7, 1),
        invoice_number="UNRELATED",
        party_name=None,
        supplier=None,
        description=None,
    )

    assert match_transaction(transaction, [matched_invoice])["status"] == "MATCHED"
    assert match_transaction(transaction, [suggested_invoice])["status"] == "SUGGESTED"
    assert match_transaction(transaction, [unmatched_invoice])["status"] == "UNMATCHED"
