import pandas as pd


def normalize_transactions(
    input_file,
    output_file
):

    df = pd.read_csv(input_file)


    # datetime
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )


    # amount
    df["amount"] = (
        pd.to_numeric(
            df["amount"],
            errors="coerce"
        )
        .fillna(0)
    )


    # description normalize
    df["description_normalized"] = (
        df["description"]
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


    # extract time feature

    df["transaction_hour"] = (
        df["transaction_date"]
        .dt.hour
    )


    df["transaction_day"] = (
        df["transaction_date"]
        .dt.day_name()
    )


    df.to_csv(
        output_file,
        index=False
    )


    return df