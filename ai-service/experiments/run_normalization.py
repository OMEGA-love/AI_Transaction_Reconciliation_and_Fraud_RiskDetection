import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT_DIR)
)


from app.normalization.transaction_normalizer import normalize_transactions
from app.normalization.invoice_normalizer import normalize_invoice



def main():

    normalize_transactions(
        "datasets/processed/transactions_clean.csv",
        "datasets/processed/transactions_normalized.csv"
    )


    normalize_invoice(
        "datasets/processed/invoices_clean.csv",
        "datasets/processed/invoices_normalized.csv"
    )


    print("Normalization completed")



if __name__ == "__main__":
    main()