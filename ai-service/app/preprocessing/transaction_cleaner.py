import pandas as pd


def clean_transactions(input_file, output_file):

    df = pd.read_csv(input_file)

    # normalize date
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )


    # normalize text
    text_columns = [
        "description",
        "reference",
        "source_module"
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


    # remove duplicate
    df = df.drop_duplicates()


    # amount validation
    df = df[df["amount"] >= 0]


    df.to_csv(
        output_file,
        index=False
    )


    return df