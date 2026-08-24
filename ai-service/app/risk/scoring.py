def calculate_risk_score(signals):

    score = sum(
        x["score"]
        for x in signals
    )


    if score >= 70:

        level = "HIGH"


    elif score >= 40:

        level = "MEDIUM"


    else:

        level = "LOW"



    return {
        "risk_score": score,
        "risk_level": level
    }