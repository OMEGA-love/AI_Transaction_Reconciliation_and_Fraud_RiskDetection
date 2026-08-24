import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent

sys.path.insert(
    0,
    str(ROOT)
)


from app.database.connection import SessionLocal

from app.database.importer import (
    import_transactions,
    import_invoices,
    import_risk_results,
    import_reconciliation
)



db = SessionLocal()


try:

    import_transactions(db)

    import_invoices(db)

    import_risk_results(db)

    import_reconciliation(db)


    print(
        "Import completed"
    )


finally:

    db.close()