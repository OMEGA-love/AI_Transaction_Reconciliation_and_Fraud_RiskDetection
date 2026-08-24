import pandas as pd

from .matcher import match_transactions


def run_reconciliation():

    invoices = pd.read_csv(
        "datasets/processed/invoices_features.csv"
    )


    transactions = pd.read_csv(
        "datasets/processed/transactions_features.csv"
    )


    result = match_transactions(
        invoices,
        transactions
    )


    result.to_csv(
        "datasets/processed/reconciliation_result.csv",
        index=False
    )


    print(
        result[
            [
                "invoice_number",
                "transaction_id",
                "score",
                "status"
            ]
        ].head()
    )


if __name__ == "__main__":

    run_reconciliation()