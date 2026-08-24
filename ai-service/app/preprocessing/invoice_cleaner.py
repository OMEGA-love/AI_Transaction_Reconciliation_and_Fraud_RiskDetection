import pandas as pd


def clean_invoice(input_file, output_file):

    df = pd.read_csv(input_file)


    text_columns = [
        "MC_NAME",
        "PARTY_NAME",
        "ITEM_NAME",
        "VCH/BILL_NO"
    ]


    for col in text_columns:

        if col in df.columns:

            df[col] = (
                df[col]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
            )


    if "VCH/BILL_DATE" in df.columns:

        df["VCH/BILL_DATE"] = pd.to_datetime(
            df["VCH/BILL_DATE"],
            errors="coerce"
        )


    df = df.drop_duplicates()


    df.to_csv(
        output_file,
        index=False
    )


    return df