import pandas as pd
import re

from .status import explain_score


def amount_score(
    invoice_amount,
    transaction_amount
):

    if invoice_amount <= 0:
        return 0


    diff = abs(
        invoice_amount - transaction_amount
    )


    percent = diff / invoice_amount


    if percent == 0:
        return 40

    if percent <= 0.01:
        return 35

    if percent <= 0.05:
        return 25

    if percent <= 0.1:
        return 15

    return 0



def date_score(
    invoice_date,
    transaction_date
):

    invoice_date = pd.to_datetime(
        invoice_date,
        errors="coerce"
    )

    transaction_date = pd.to_datetime(
        transaction_date,
        errors="coerce"
    )


    if pd.isna(invoice_date) or pd.isna(transaction_date):
        return 0


    diff = abs(
        (transaction_date - invoice_date).days
    )


    if diff == 0:
        return 20

    if diff <= 3:
        return 15

    if diff <= 7:
        return 10

    return 0



def normalize_text(value):

    if pd.isna(value):
        return ""

    value = str(value).lower()

    value = re.sub(
        r"[^a-z0-9]",
        " ",
        value
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()



def text_similarity(
    source,
    target
):

    source = normalize_text(source)
    target = normalize_text(target)


    if not source or not target:
        return 0


    words = source.split()


    matched = 0

    for word in words:

        if word in target:
            matched += 1


    if matched == 0:
        return 0


    ratio = matched / len(words)


    if ratio >= 0.8:
        return 10

    if ratio >= 0.4:
        return 5


    return 0



def reference_score(
    invoice_number,
    reference
):

    invoice_number = normalize_text(
        invoice_number
    )

    reference = normalize_text(
        reference
    )


    if not invoice_number:
        return 0


    if invoice_number in reference:
        return 20


    return 0



def calculate_match_score(
    invoice,
    transaction
):

    score = 0


    score += amount_score(
        invoice.get(
            "amount_normalized",
            0
        ),
        transaction.get(
            "amount",
            0
        )
    )


    score += date_score(
        invoice.get(
            "invoice_date_normalized"
        ),
        transaction.get(
            "transaction_date"
        )
    )


    score += reference_score(
        invoice.get(
            "VCH/BILL_NO",
            ""
        ),
        transaction.get(
            "reference",
            ""
        )
    )


    score += text_similarity(
        invoice.get(
            "party_name_normalized",
            ""
        ),
        transaction.get(
            "description_normalized",
            ""
        )
    )


    return score



def get_explanation(score):
    return explain_score(score)
