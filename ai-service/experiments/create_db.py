import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT_DIR)
)


from app.database.connection import engine

from app.database.models import (
    Base,
    Transaction,
    Invoice,
    RiskResult,
    ReconciliationResult
)


Base.metadata.create_all(
    bind=engine
)


print("Database created")