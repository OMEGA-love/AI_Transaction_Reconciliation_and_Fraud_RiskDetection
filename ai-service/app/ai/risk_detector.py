from datetime import datetime



def detect_risk(transaction, history=None):


    score = 0

    reasons = []



    amount = getattr(
        transaction,
        "amount",
        0
    ) or 0



    # =====================
    # Amount abnormal
    # =====================

    if amount >= 100000000:


        score += 40


        reasons.append(
            "Giao dịch giá trị lớn"
        )


    elif amount >= 50000000:


        score += 20


        reasons.append(
            "Số tiền cao hơn bình thường"
        )




    # =====================
    # Frequency
    # =====================

    if history:


        same_count = len(history)


        if same_count >= 10:


            score += 30


            reasons.append(
                "Tần suất giao dịch cao"
            )



    # =====================
    # Description
    # =====================

    description = (

        getattr(
            transaction,
            "description",
            ""
        )

        or ""

    ).lower()



    suspicious_words = [

        "test",

        "abc",

        "refund",

        "unknown",

        "temp"

    ]



    for word in suspicious_words:


        if word in description:


            score += 20


            reasons.append(

                f"Nội dung bất thường: {word}"

            )

            break




    # =====================
    # Level
    # =====================

    if score >= 70:

        level = "HIGH"


    elif score >= 40:

        level = "MEDIUM"


    else:

        level = "LOW"



    return {


        "risk_score":

            score,


        "risk_level":

            level,


        "reasons":

            reasons

    }