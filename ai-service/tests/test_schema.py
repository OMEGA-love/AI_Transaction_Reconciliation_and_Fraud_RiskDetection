from app.schemas.transaction import TransactionSchema
from datetime import datetime


def test_transaction_schema():

    transaction = TransactionSchema(
        id="TX001",
        bank_account_id="ACC001",
        transaction_date=datetime.now(),
        description="Thanh toán hóa đơn",
        amount=1000000,
        is_reconciled=False
    )

    assert transaction.amount == 1000000
