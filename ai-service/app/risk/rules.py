import pandas as pd



def check_amount_spike(row):

    if row["amount_ratio_to_avg"] >= 3:

        return {
            "rule": "AMOUNT_SPIKE",
            "score": 40,
            "message": "Transaction amount higher than normal"
        }

    return None



def check_unusual_time(row):

    if row["is_night_transaction"]:

        return {
            "rule": "UNUSUAL_TIME",
            "score": 20,
            "message": "Transaction happened at unusual hour"
        }

    return None



def check_duplicate(row):

    if row["duplicate_count"] > 1:

        return {
            "rule": "DUPLICATE_TRANSACTION",
            "score": 30,
            "message": "Duplicate transaction detected"
        }

    return None



def check_frequency(row):

    if row["description_frequency"] >= 5:

        return {
            "rule": "HIGH_FREQUENCY",
            "score": 20,
            "message": "High repeated transaction pattern"
        }

    return None



def evaluate_rules(row):

    signals = []

    rules = [
        check_amount_spike,
        check_unusual_time,
        check_duplicate,
        check_frequency
    ]


    for rule in rules:

        result = rule(row)

        if result:

            signals.append(result)


    return signals