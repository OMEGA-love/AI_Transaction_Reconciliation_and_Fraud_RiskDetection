import pandas as pd


def build_invoice_features(
    input_file,
    output_file
):

    df = pd.read_csv(input_file)


    # Date
    if "invoice_date_normalized" in df.columns:

        df["invoice_date_normalized"] = pd.to_datetime(
            df["invoice_date_normalized"],
            errors="coerce"
        )


    # Amount
    if "amount_normalized" in df.columns:

        df["amount_normalized"] = pd.to_numeric(
            df["amount_normalized"],
            errors="coerce"
        ).fillna(0)


    # Text length

    if "party_name_normalized" in df.columns:

        df["party_name_length"] = (
            df["party_name_normalized"]
            .str.len()
        )


    if "item_name_normalized" in df.columns:

        df["item_name_length"] = (
            df["item_name_normalized"]
            .str.len()
        )


    # Invoice amount distribution

    df["amount_log"] = (
        df["amount_normalized"]
        .apply(
            lambda x: 0 if x <= 0 else __import__("math").log(x)
        )
    )


    df.to_csv(
        output_file,
        index=False
    )


    return df