import pandas as pd


def get_candidates(
    invoice,
    transactions
):

    candidates = transactions.copy()


    # amount range ±10%

    amount = invoice["amount_normalized"]


    if amount > 0:

        candidates = candidates[
            (
                candidates["amount"]
                >= amount * 0.9
            )
            &
            (
                candidates["amount"]
                <= amount * 1.1
            )
        ]


    # date range ±7 days

    if "transaction_date" in candidates.columns:

        candidates["transaction_date"] = pd.to_datetime(
            candidates["transaction_date"],
            errors="coerce"
        )


        invoice_date = pd.to_datetime(
            invoice["invoice_date_normalized"],
            errors="coerce"
        )


        if not pd.isna(invoice_date):

            candidates = candidates[
                (
                    candidates["transaction_date"]
                    >= invoice_date - pd.Timedelta(days=7)
                )
                &
                (
                    candidates["transaction_date"]
                    <= invoice_date + pd.Timedelta(days=7)
                )
            ]


    return candidates