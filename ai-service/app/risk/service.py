import pandas as pd

from .rules import evaluate_rules
from .scoring import calculate_risk_score



def run_risk_detection():

    df = pd.read_csv(
        "datasets/processed/transactions_features.csv"
    )


    results = []


    for _, row in df.iterrows():

        signals = evaluate_rules(row)


        risk = calculate_risk_score(
            signals
        )


        results.append({

            "transaction_id":
                row["id"],

            "amount":
                row["amount"],

            "risk_score":
                risk["risk_score"],

            "risk_level":
                risk["risk_level"],

            "signals":
                ",".join(
                    [
                        x["rule"]
                        for x in signals
                    ]
                )

        })


    result = pd.DataFrame(results)


    result.to_csv(
        "datasets/processed/risk_result.csv",
        index=False
    )


    print(
        result.sort_values(
            "risk_score",
            ascending=False
        ).head(10)
    )


if __name__ == "__main__":
    run_risk_detection()