import pandas as pd

from .allocation import (
    find_transaction_combination
)


def match_one_invoice_many_transactions(
    invoice,
    transactions
):

    matched_transactions = find_transaction_combination(
        invoice["amount_normalized"],
        transactions
    )


    if matched_transactions.empty:

        return None


    return {

        "invoice_number":
            invoice.get(
                "VCH/BILL_NO",
                ""
            ),


        "transaction_ids":
            ",".join(
                matched_transactions["id"]
                .astype(str)
                .tolist()
            ),


       "allocated_amount":
            float(
                matched_transactions["amount"]
                .sum()
    ),


        "status":
            "MATCHED"

    }