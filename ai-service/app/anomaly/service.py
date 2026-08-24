import pandas as pd

from .model import (
    train_model,
    save_model,
    FEATURES
)



def run_anomaly_detection():

    df = pd.read_csv(
        "datasets/processed/transactions_features.csv"
    )


    model = train_model(df)


    df["anomaly"] = model.predict(
        df[FEATURES]
    )


    df["anomaly_score"] = model.decision_function(
        df[FEATURES]
    )


    # 1 = normal
    # -1 = anomaly

    df["is_anomaly"] = (
        df["anomaly"] == -1
    )


    df.to_csv(
        "datasets/processed/anomaly_result.csv",
        index=False
    )


    save_model(
        model,
        "datasets/processed/anomaly_model.pkl"
    )


    print(
        df[
            [
                "id",
                "amount",
                "is_anomaly",
                "anomaly_score"
            ]
        ]
        .head(20)
    )


if __name__ == "__main__":
    run_anomaly_detection()