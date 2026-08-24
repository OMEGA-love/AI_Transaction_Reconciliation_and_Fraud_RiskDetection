import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import get_db
from app.database.models import Invoice, Transaction
from app.validation.files import FileValidationError, read_validated_upload
from app.validation.imports import ImportDataValidationError, parse_import_workbook


router = APIRouter(prefix="/api/import", tags=["Import"])


def _validation_error(exc: ImportDataValidationError) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={"message": exc.message, "errors": exc.errors},
    )


async def _validated_records(file: UploadFile, kind: str) -> list[dict]:
    try:
        content, _ = await read_validated_upload(
            file, "spreadsheet", settings.spreadsheet_upload_bytes
        )
        return parse_import_workbook(content, kind)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ImportDataValidationError as exc:
        raise _validation_error(exc) from exc


def _transaction_duplicate_errors(db: Session, records: list[dict]) -> list[dict]:
    errors: list[dict] = []
    supplied_ids = [record["id"] for record in records if record["id"]]
    supplied_references = [
        record["reference"] for record in records if record["reference"]
    ]

    existing_ids = set()
    if supplied_ids:
        existing_ids = {
            value
            for (value,) in db.query(Transaction.id)
            .filter(Transaction.id.in_(supplied_ids))
            .all()
        }
    existing_references = set()
    if supplied_references:
        existing_references = {
            value.casefold()
            for (value,) in db.query(Transaction.reference)
            .filter(func.lower(Transaction.reference).in_([v.casefold() for v in supplied_references]))
            .all()
            if value
        }

    dates = [record["transaction_date"] for record in records]
    amounts = sorted({record["amount"] for record in records})
    existing_natural_keys = {
        (
            item.transaction_date,
            round(float(item.amount), 2),
            (item.description or "").casefold(),
            (item.reference or "").casefold(),
        )
        for item in db.query(Transaction)
        .filter(
            Transaction.transaction_date.between(min(dates), max(dates)),
            Transaction.amount.in_(amounts),
        )
        .all()
    }

    for index, record in enumerate(records, start=2):
        if record["id"] in existing_ids:
            errors.append(
                {"row": index, "column": "id", "message": "id already exists"}
            )
        if record["reference"] and record["reference"].casefold() in existing_references:
            errors.append(
                {
                    "row": index,
                    "column": "reference",
                    "message": "reference already exists",
                }
            )
        natural_key = (
            record["transaction_date"],
            record["amount"],
            record["description"].casefold(),
            (record["reference"] or "").casefold(),
        )
        if natural_key in existing_natural_keys:
            errors.append(
                {"row": index, "column": None, "message": "transaction already exists"}
            )
    return errors


def _invoice_duplicate_errors(db: Session, records: list[dict]) -> list[dict]:
    supplied_ids = [record["id"] for record in records if record["id"]]
    invoice_numbers = [record["invoice_number"].casefold() for record in records]
    existing_ids = set()
    if supplied_ids:
        existing_ids = {
            value
            for (value,) in db.query(Invoice.id).filter(Invoice.id.in_(supplied_ids)).all()
        }
    existing_numbers = {
        value.casefold()
        for (value,) in db.query(Invoice.invoice_number)
        .filter(func.lower(Invoice.invoice_number).in_(invoice_numbers))
        .all()
    }

    errors: list[dict] = []
    for index, record in enumerate(records, start=2):
        if record["id"] in existing_ids:
            errors.append(
                {"row": index, "column": "id", "message": "id already exists"}
            )
        if record["invoice_number"].casefold() in existing_numbers:
            errors.append(
                {
                    "row": index,
                    "column": "invoice_number",
                    "message": "invoice_number already exists",
                }
            )
    return errors


async def import_transactions_file(file: UploadFile, db: Session) -> dict:
    records = await _validated_records(file, "transaction")
    duplicate_errors = _transaction_duplicate_errors(db, records)
    if duplicate_errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Duplicate transaction data", "errors": duplicate_errors},
        )

    items = [
        Transaction(
            id=record["id"] or str(uuid.uuid4()),
            transaction_date=record["transaction_date"],
            description=record["description"],
            amount=record["amount"],
            reference=record["reference"],
            is_reconciled=False,
        )
        for record in records
    ]
    try:
        db.add_all(items)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Transactions imported successfully", "records": len(items)}


async def import_invoices_file(file: UploadFile, db: Session) -> dict:
    records = await _validated_records(file, "invoice")
    duplicate_errors = _invoice_duplicate_errors(db, records)
    if duplicate_errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Duplicate invoice data", "errors": duplicate_errors},
        )

    items = [
        Invoice(
            id=record["id"] or str(uuid.uuid4()),
            invoice_number=record["invoice_number"],
            invoice_date=record["invoice_date"],
            party_name=record["party_name"],
            amount=record["amount"],
            is_reconciled=False,
        )
        for record in records
    ]
    try:
        db.add_all(items)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Invoices imported successfully", "records": len(items)}


@router.post("/transactions")
async def import_transactions(
    file: UploadFile = File(...), db: Session = Depends(get_db)
):
    return await import_transactions_file(file, db)


@router.post("/invoices")
async def import_invoices(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return await import_invoices_file(file, db)
