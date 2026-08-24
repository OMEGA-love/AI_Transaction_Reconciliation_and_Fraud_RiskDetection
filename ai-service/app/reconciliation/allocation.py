import pandas as pd


def find_transaction_combination(
    invoice_amount,
    transactions,
    tolerance=0.01
):

    selected = []

    total = 0


    for _, transaction in transactions.iterrows():

        selected.append(transaction)

        total += transaction["amount"]


        diff = abs(
            total - invoice_amount
        )


        if diff <= invoice_amount * tolerance:

            return pd.DataFrame(selected)


    return pd.DataFrame()