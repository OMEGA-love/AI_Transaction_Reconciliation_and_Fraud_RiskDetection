from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import models  # noqa: F401
from app.database.migrations import initialize_database
from app.ml.matching.inference import get_matching_predictor
from app.ml.risk.inference import get_risk_predictor
from app.api import (
    dashboard,
    import_data,
    invoice,
    matching,
    ocr,
    reconciliation,
    reconciliation_result,
    risk,
    transaction,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    matching_predictor = get_matching_predictor()
    risk_predictor = get_risk_predictor()
    matching_predictor.load()
    risk_predictor.load()
    try:
        yield
    finally:
        matching_predictor.unload()
        risk_predictor.unload()


app = FastAPI(
    title="AI Reconciliation Service",
    version="1.1.0",
    lifespan=lifespan,
)


allow_all_origins = "*" in settings.cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all_origins else list(settings.cors_origins),
    allow_credentials=not allow_all_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


for api_router in (
    dashboard.router,
    invoice.router,
    ocr.router,
    transaction.router,
    import_data.router,
    matching.router,
    reconciliation.router,
    reconciliation_result.router,
    risk.router,
):
    app.include_router(api_router)


@app.get("/")
def root():
    return {"service": "AI Reconciliation", "status": "running"}
