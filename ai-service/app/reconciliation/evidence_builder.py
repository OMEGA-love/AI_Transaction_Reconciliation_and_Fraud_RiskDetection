def build_evidence(
    invoice,
    transaction
):

    evidence = []


    if (
        invoice.get("amount_normalized")
        ==
        transaction.get("amount")
    ):

        evidence.append({
            "field": "amount",
            "score": 40,
            "message": "Amount exactly matched"
        })


    evidence.append({
        "field": "date",
        "score": 0,
        "message": "Date evaluated"
    })


    invoice_no = str(
        invoice.get(
            "VCH/BILL_NO",
            ""
        )
    )


    reference = str(
        transaction.get(
            "reference",
            ""
        )
    )


    if invoice_no and invoice_no in reference:

        evidence.append({
            "field": "reference",
            "score": 20,
            "message": "Invoice number found in reference"
        })


    return evidence