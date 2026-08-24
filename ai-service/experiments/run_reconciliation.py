import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT_DIR)
)


from app.reconciliation.service import run_reconciliation


if __name__ == "__main__":
    run_reconciliation()