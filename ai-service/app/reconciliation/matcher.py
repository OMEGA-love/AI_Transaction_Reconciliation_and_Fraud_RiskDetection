import pandas as pd

from .scoring import calculate_match_score
from .candidate import get_candidates
from .evidence_builder import build_evidence
from .status import classify_score, explain_score


def match_transactions(
    invoices: pd.DataFrame,
    transactions: pd.DataFrame
):

    results = []


    for _, invoice in invoices.iterrows():

        best_match = None
        best_score = 0


        # Lọc transaction có khả năng match
        candidates = get_candidates(
            invoice,
            transactions
        )


        for _, transaction in candidates.iterrows():

            score = calculate_match_score(
                invoice,
                transaction
            )


            if score > best_score:

                best_score = score
                best_match = transaction



        status = classify_score(best_score).value



        # Evidence

        evidence = []

        if best_match is not None:

            evidence = build_evidence(
                invoice,
                best_match
            )


        # Result

        results.append({

            "invoice_number":
                invoice.get(
                    "VCH/BILL_NO",
                    ""
                ),


            "transaction_id":
                (
                    best_match["id"]
                    if best_match is not None
                    else None
                ),


            "score":
                best_score,


            "status":
                status,


            "explanation":
                explain_score(best_score),


            "evidence":
                evidence

        })


    return pd.DataFrame(results)
