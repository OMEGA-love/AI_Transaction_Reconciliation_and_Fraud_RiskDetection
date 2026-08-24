import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.append(str(ROOT_DIR))


from app.preprocessing.transaction_cleaner import clean_transactions
from app.preprocessing.invoice_cleaner import clean_invoice


clean_transactions(
    "datasets/raw/bank_transactions.csv",
    "datasets/processed/transactions_clean.csv"
)


clean_invoice(
    "datasets/raw/invoice_data.csv",
    "datasets/processed/invoices_clean.csv"
)


print("Cleaning completed")