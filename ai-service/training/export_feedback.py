import argparse
from pathlib import Path

import pandas as pd

from app.database.connection import SessionLocal
from app.database.models import Invoice, MatchingFeedback, Transaction


DEFAULT_OUTPUT = Path("datasets/feedback/matching_labels.csv")


def export_feedback(output: Path) -> int:
    db = SessionLocal()
    try:
        rows = (
            db.query(MatchingFeedback, Invoice, Transaction)
            .join(Transaction, Transaction.id == MatchingFeedback.transaction_id)
            .outerjoin(Invoice, Invoice.id == MatchingFeedback.invoice_id)
            .order_by(MatchingFeedback.reviewed_date, MatchingFeedback.id)
            .all()
        )
        records = [
            {
                "feedback_id": feedback.id,
                "reconciliation_id": feedback.reconciliation_id,
                "invoice_id": feedback.invoice_id,
                "invoice_number": invoice.invoice_number if invoice else None,
                "invoice_date": invoice.invoice_date if invoice else None,
                "invoice_amount": float(invoice.amount) if invoice else None,
                "invoice_party_name": (
                    invoice.party_name or invoice.supplier if invoice else None
                ),
                "invoice_description": invoice.description if invoice else None,
                "transaction_id": feedback.transaction_id,
                "transaction_date": transaction.transaction_date,
                "transaction_amount": float(transaction.amount),
                "transaction_description": transaction.description,
                "transaction_reference": transaction.reference,
                "predicted_status": feedback.predicted_status,
                "probability": feedback.probability,
                "final_label": int(feedback.final_label),
                "prediction_source": feedback.prediction_source,
                "model_version": feedback.model_version,
                "reviewed_date": feedback.reviewed_date,
                "data_source": "USER_REVIEW",
            }
            for feedback, invoice, transaction in rows
        ]
    finally:
        db.close()

    columns = [
        "feedback_id",
        "reconciliation_id",
        "invoice_id",
        "invoice_number",
        "invoice_date",
        "invoice_amount",
        "invoice_party_name",
        "invoice_description",
        "transaction_id",
        "transaction_date",
        "transaction_amount",
        "transaction_description",
        "transaction_reference",
        "predicted_status",
        "probability",
        "final_label",
        "prediction_source",
        "model_version",
        "reviewed_date",
        "data_source",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records, columns=columns).to_csv(output, index=False)
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export reviewed matching labels")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    count = export_feedback(arguments.output)
    print(f"Exported {count} reviewed labels to {arguments.output}")


if __name__ == "__main__":
    main()
