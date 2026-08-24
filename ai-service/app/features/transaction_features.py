import pandas as pd


def build_transaction_features(
    input_file,
    output_file
):

    df = pd.read_csv(input_file)


    # datetime
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )


    # ==========================
    # TIME FEATURES
    # ==========================

    df["hour"] = (
        df["transaction_date"]
        .dt.hour
    )


    df["day_of_week"] = (
        df["transaction_date"]
        .dt.dayofweek
    )


    df["is_night_transaction"] = (
        (df["hour"] < 6)
        |
        (df["hour"] >= 22)
    )


    # ==========================
    # AMOUNT FEATURES
    # ==========================

    account_avg = (
        df.groupby(
            "bank_account_id"
        )["amount"]
        .transform("mean")
    )


    df["amount_ratio_to_avg"] = (
        df["amount"]
        /
        account_avg
    )


    df["amount_ratio_to_avg"] = (
        df["amount_ratio_to_avg"]
        .fillna(0)
    )


    # ==========================
    # COUNTERPARTY FEATURES
    # ==========================

    df["description_length"] = (
        df["description_normalized"]
        .str.len()
    )


    # số lần xuất hiện receiver/content
    df["description_frequency"] = (
        df.groupby(
            "description_normalized"
        )["id"]
        .transform("count")
    )


    # ==========================
    # DUPLICATE FEATURE
    # ==========================

    df["duplicate_key"] = (
        df["amount"].astype(str)
        +
        "_"
        +
        df["description_normalized"]
    )


    df["duplicate_count"] = (
        df.groupby(
            "duplicate_key"
        )["id"]
        .transform("count")
    )


    df.to_csv(
        output_file,
        index=False
    )


    return df