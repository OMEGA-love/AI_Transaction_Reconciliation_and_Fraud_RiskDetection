import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT_DIR)
)


from app.features.transaction_features import (
    build_transaction_features
)


def main():

    build_transaction_features(
        "datasets/processed/transactions_normalized.csv",
        "datasets/processed/transactions_features.csv"
    )


    print("Feature engineering completed")


if __name__ == "__main__":
    main()