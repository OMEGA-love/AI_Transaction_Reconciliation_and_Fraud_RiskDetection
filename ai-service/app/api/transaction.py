from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.api.import_data import import_transactions_file
from app.database.connection import get_db


router = APIRouter(prefix="/api/transaction", tags=["Transaction"])


@router.post("/import")
async def import_transaction(
    file: UploadFile = File(...), db: Session = Depends(get_db)
):
    return await import_transactions_file(file, db)
