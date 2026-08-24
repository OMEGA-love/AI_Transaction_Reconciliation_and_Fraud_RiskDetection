import pandas as pd
import uuid

from sqlalchemy.orm import Session

from .models import (
    Transaction,
    Invoice,
    RiskResult,
    ReconciliationResult
)
from app.reconciliation.status import ReviewStatus, classify_score



def import_transactions(
    db: Session
):

    df = pd.read_csv(
        "datasets/processed/transactions_features.csv"
    )


    for _, row in df.iterrows():

        item = Transaction(

            id=row["id"],

            bank_account_id=row["bank_account_id"],

            description=row["description"],

            amount=float(
                row["amount"]
            ),

            is_reconciled=bool(
                row["is_reconciled"]
            )
        )


        db.merge(item)


    db.commit()



def import_invoices(
    db: Session
):

    df = pd.read_csv(
        "datasets/processed/invoices_features.csv"
    )


    for _, row in df.iterrows():

        item = Invoice(

            id=str(uuid.uuid4()),

            invoice_number=str(
                row.get(
                    "VCH/BILL_NO",
                    ""
                )
            ),

            party_name=str(
                row.get(
                    "PARTY_NAME",
                    ""
                )
            ),

            amount=float(
                row.get(
                    "amount_normalized",
                    0
                )
            )
        )


        db.add(item)


    db.commit()



def import_risk_results(
    db: Session
):

    df = pd.read_csv(
        "datasets/processed/final_risk_result.csv"
    )


    for _, row in df.iterrows():

        item = RiskResult(

            id=str(uuid.uuid4()),

            transaction_id=row["transaction_id"],

            risk_score=float(
                row["risk_score"]
            ),

            risk_level=row["risk_level"],

            signals=str(
                row["signals"]
            )

        )


        db.add(item)


    db.commit()



def import_reconciliation(
    db: Session
):

    df = pd.read_csv(
        "datasets/processed/reconciliation_result.csv"
    )


    invoice_by_number = {
        invoice.invoice_number: invoice.id
        for invoice in db.query(Invoice.id, Invoice.invoice_number).all()
    }
    transaction_ids = {
        transaction_id
        for (transaction_id,) in db.query(Transaction.id).all()
    }

    items = []
    for _, row in df.iterrows():
        transaction_id = str(row.get("transaction_id", ""))
        if not transaction_id or transaction_id == "nan" or transaction_id not in transaction_ids:
            continue
        invoice_number = str(row.get("invoice_number", ""))
        score = max(0.0, min(100.0, float(row.get("score", 0) or 0)))
        items.append(
            ReconciliationResult(
                id=str(uuid.uuid4()),
                invoice_id=invoice_by_number.get(invoice_number),
                transaction_id=transaction_id,
                score=score,
                status=classify_score(score).value,
                review_status=ReviewStatus.PENDING.value,
                explanation=str(row.get("explanation", "")),
            )
        )

    db.add_all(items)
    db.commit()
