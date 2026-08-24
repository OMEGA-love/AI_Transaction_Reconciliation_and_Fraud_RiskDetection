import pandas as pd


invoice = pd.read_csv(
    "datasets/processed/invoices_features.csv"
)

transaction = pd.read_csv(
    "datasets/processed/transactions_features.csv"
)


print("=== INVOICE ===")

print(
    invoice.iloc[0]
)


print("\n=== TRANSACTION ===")

print(
    transaction.iloc[0]
)