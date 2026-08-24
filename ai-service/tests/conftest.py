import os


os.environ["DATABASE_URL"] = "sqlite:///./test_ai_reconciliation.db"
os.environ["MATCHING_MATCHED_THRESHOLD"] = "80"
os.environ["MATCHING_SUGGESTED_THRESHOLD"] = "50"
