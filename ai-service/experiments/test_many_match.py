import pandas as pd

import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent

sys.path.insert(
    0,
    str(ROOT)
)


from app.reconciliation.many_matcher import (
    match_one_invoice_many_transactions
)



invoice = {

    "VCH/BILL_NO": "TEST001",

    "amount_normalized": 100000000

}



transactions = pd.DataFrame([

    {
        "id": "TX001",
        "amount": 30000000
    },

    {
        "id": "TX002",
        "amount": 70000000
    }

])


result = match_one_invoice_many_transactions(
    invoice,
    transactions
)


print(result)