import pandas as pd


def normalize_invoice(
    input_file,
    output_file
):

    df = pd.read_csv(input_file)


    text_columns = [
        "MC_NAME",
        "PARTY_NAME",
        "ITEM_NAME",
        "VCH/BILL_NO"
    ]


    for col in text_columns:

        if col in df.columns:

            df[col + "_normalized"] = (
                df[col]
                .fillna("")
                .astype(str)
                .str.lower()
                .str.replace(
                    r"\s+",
                    " ",
                    regex=True
                )
                .str.strip()
            )


    if "VCH/BILL_DATE" in df.columns:

        df["invoice_date_normalized"] = (
            pd.to_datetime(
                df["VCH/BILL_DATE"],
                errors="coerce"
            )
        )


    df["amount_normalized"] = (
        pd.to_numeric(
            df["AMOUNT"],
            errors="coerce"
        )
        .fillna(0)
    )


    df.to_csv(
        output_file,
        index=False
    )


    return df