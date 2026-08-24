import pandas as pd

from .rules import evaluate_rules
from .final_scoring import calculate_final_risk



def run_final_risk():

    df = pd.read_csv(
        "datasets/processed/anomaly_result.csv"
    )


    results = []


    for _, row in df.iterrows():

        signals = evaluate_rules(row)


        rule_score = sum(
            x["score"]
            for x in signals
        )


        risk = calculate_final_risk(
            rule_score,
            row["anomaly_score"]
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
                    +
                    (
                        ["AI_ANOMALY"]
                        if row["is_anomaly"]
                        else []
                    )
                )

        })


    result = pd.DataFrame(results)


    result.sort_values(
        "risk_score",
        ascending=False
    ).to_csv(
        "datasets/processed/final_risk_result.csv",
        index=False
    )


    print(
        result.sort_values(
            "risk_score",
            ascending=False
        ).head(10)
    )



if __name__ == "__main__":
    run_final_risk()