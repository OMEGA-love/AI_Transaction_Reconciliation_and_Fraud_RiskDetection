import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent

sys.path.insert(
    0,
    str(ROOT)
)


from app.risk.service import run_risk_detection


run_risk_detection()