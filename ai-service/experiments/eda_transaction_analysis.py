import pandas as pd


FILE = "datasets/raw/bank_transactions.csv"


def main():
    df = pd.read_csv(FILE)

    print("=== Reconciled ===")
    print(df["is_reconciled"].value_counts())

    print("\n=== Transaction Type ===")
    print(df["transaction_type"].value_counts())

    print("\n=== Amount ===")
    print(df["amount"].describe())

    print("\n=== Top Description ===")
    print(df["description"].value_counts().head(20))

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"]
    )

    print("\n=== Date Range ===")
    print("From:", df["transaction_date"].min())
    print("To:", df["transaction_date"].max())


if __name__ == "__main__":
    main()