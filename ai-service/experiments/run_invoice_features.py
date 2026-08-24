import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT_DIR)
)


from app.features.invoice_features import (
    build_invoice_features
)


def main():

    build_invoice_features(
        "datasets/processed/invoices_normalized.csv",
        "datasets/processed/invoices_features.csv"
    )


    print("Invoice feature engineering completed")


if __name__ == "__main__":
    main()