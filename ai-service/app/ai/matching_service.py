from app.ai.matcher import match_transaction
from app.reconciliation.status import ReconciliationStatus


def find_best_invoice(transaction, invoices):
    invoice_list = list(invoices)
    result = match_transaction(transaction, invoice_list)
    if result is None:
        return {
            "invoice": None,
            "score": 0.0,
            "status": ReconciliationStatus.UNMATCHED.value,
            "reason": "No invoices are available for matching",
        }

    invoice_by_id = {invoice.id: invoice for invoice in invoice_list}
    return {
        "invoice": invoice_by_id.get(result["invoice_id"]),
        "score": result["score"],
        "status": result["status"],
        "reason": result["explanation"],
    }
