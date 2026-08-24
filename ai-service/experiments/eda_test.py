import pandas as pd


BANK_FILE = "datasets/raw/bank_transactions.csv"
INVOICE_FILE = "datasets/raw/invoice_data.csv"


def inspect_file(path):

    print("\n====================")
    print(path)
    print("====================")

    df = pd.read_csv(path)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nShape:")
    print(df.shape)

    print("\nFirst rows:")
    print(df.head())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())


def main():

    inspect_file(BANK_FILE)

    inspect_file(INVOICE_FILE)


if __name__ == "__main__":
    main()