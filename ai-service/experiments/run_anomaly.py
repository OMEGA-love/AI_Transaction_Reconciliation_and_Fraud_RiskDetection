import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent

sys.path.insert(
    0,
    str(ROOT)
)


from app.anomaly.service import run_anomaly_detection


run_anomaly_detection()