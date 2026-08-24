def calculate_final_risk(
    rule_score,
    anomaly_score
):

    # anomaly_score:
    # IsolationForest:
    # càng thấp càng bất thường

    ml_score = 0


    if anomaly_score < 0:

        ml_score = 40

    elif anomaly_score < 0.05:

        ml_score = 25

    elif anomaly_score < 0.1:

        ml_score = 10



    final_score = (
        rule_score * 0.6
        +
        ml_score * 0.4
    )


    final_score = round(
        final_score,
        2
    )


    if final_score >= 80:

        level = "CRITICAL"


    elif final_score >= 60:

        level = "HIGH"


    elif final_score >= 30:

        level = "MEDIUM"


    else:

        level = "LOW"



    return {
        "risk_score": final_score,
        "risk_level": level
    }