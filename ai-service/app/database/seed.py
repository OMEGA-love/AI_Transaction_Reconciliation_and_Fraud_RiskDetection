import random
import uuid
from datetime import datetime, timedelta

from app.database.connection import SessionLocal
from app.database.models import Invoice, ReconciliationResult, RiskResult, Transaction
from app.reconciliation.status import ReviewStatus, classify_score, explain_score


def seed():
    db = SessionLocal()
    try:
        db.query(RiskResult).delete()
        db.query(ReconciliationResult).delete()
        db.query(Transaction).delete()
        db.query(Invoice).delete()
        db.commit()

        transactions = []
        invoices = []
        for index in range(100):
            amount = random.choice([1000000, 2500000, 5000000, 10000000, 20000000])
            transaction = Transaction(
                id=str(uuid.uuid4()),
                bank_account_id="BANK001",
                transaction_date=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
                description=f"Thanh toan hoa don HD{index + 1:05}",
                reference=f"HD{index + 1:05}",
                amount=amount,
                is_reconciled=False,
            )
            invoice = Invoice(
                id=str(uuid.uuid4()),
                invoice_number=f"HD{index + 1:05}",
                invoice_date=transaction.transaction_date,
                party_name=f"Customer {index + 1}",
                amount=amount,
                is_reconciled=False,
            )
            transactions.append(transaction)
            invoices.append(invoice)

        db.add_all(transactions + invoices)
        db.flush()

        for index, (transaction, invoice) in enumerate(zip(transactions, invoices)):
            score = random.uniform(45, 100) if index < 90 else random.uniform(0, 44.99)
            db.add(
                ReconciliationResult(
                    id=str(uuid.uuid4()),
                    invoice_id=invoice.id,
                    transaction_id=transaction.id,
                    score=score,
                    status=classify_score(score).value,
                    explanation=explain_score(score),
                    review_status=ReviewStatus.PENDING.value,
                )
            )

        for transaction in transactions[:10]:
            db.add(
                RiskResult(
                    id=str(uuid.uuid4()),
                    transaction_id=transaction.id,
                    risk_score=random.uniform(80, 99),
                    risk_level="HIGH",
                    signals="Amount abnormal",
                )
            )

        db.commit()
        print("Seed completed")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
