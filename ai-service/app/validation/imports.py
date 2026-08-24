import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from typing import Literal

from openpyxl import load_workbook
from openpyxl.utils.datetime import from_excel

from app.config import settings


class ImportDataValidationError(ValueError):
    def __init__(self, message: str, errors: list[dict]):
        super().__init__(message)
        self.message = message
        self.errors = errors


COLUMN_ALIASES = {
    "transaction": {
        "id": {"id", "transaction_id"},
        "transaction_date": {"transaction_date", "date"},
        "description": {"description", "content"},
        "amount": {"amount"},
        "reference": {"reference", "ref", "transaction_reference"},
    },
    "invoice": {
        "id": {"id", "invoice_id"},
        "invoice_number": {"invoice_number", "invoice_no", "number"},
        "invoice_date": {"invoice_date", "date"},
        "party_name": {"party_name", "supplier", "company_name"},
        "amount": {"amount", "total_amount"},
    },
}

REQUIRED_COLUMNS = {
    "transaction": {"transaction_date", "description", "amount"},
    "invoice": {"invoice_number", "amount"},
}


def _normalize_header(value) -> str:
    text = str(value or "").strip().lower()
    return re.sub(r"[\s\-]+", "_", text)


def _column_map(headers: tuple, kind: str) -> dict[str, int]:
    aliases = COLUMN_ALIASES[kind]
    result: dict[str, int] = {}
    errors: list[dict] = []
    for index, raw_header in enumerate(headers):
        header = _normalize_header(raw_header)
        if not header:
            continue
        canonical = next((name for name, names in aliases.items() if header in names), None)
        if canonical is None:
            continue
        if canonical in result:
            errors.append(
                {"row": 1, "column": canonical, "message": "Duplicate header column"}
            )
        else:
            result[canonical] = index

    for required in sorted(REQUIRED_COLUMNS[kind] - set(result)):
        errors.append({"row": 1, "column": required, "message": "Required column is missing"})
    if errors:
        raise ImportDataValidationError("Invalid spreadsheet headers", errors)
    return result


def _value(row: tuple, columns: dict[str, int], name: str):
    index = columns.get(name)
    return row[index] if index is not None and index < len(row) else None


def _text(value, field: str, row_number: int, required: bool = False, max_length: int = 255):
    if value is None:
        value = ""
    text = str(value).strip()
    if required and not text:
        raise ValueError(f"{field} is required")
    if len(text) > max_length:
        raise ValueError(f"{field} exceeds {max_length} characters")
    return text or None


def _amount(value) -> float:
    if value is None or isinstance(value, bool):
        raise ValueError("amount is required and must be numeric")
    if isinstance(value, str):
        normalized = value.strip().replace(" ", "")
        if not normalized:
            raise ValueError("amount is required")
        if "," in normalized and "." in normalized:
            decimal_separator = "," if normalized.rfind(",") > normalized.rfind(".") else "."
            thousands_separator = "." if decimal_separator == "," else ","
            normalized = normalized.replace(thousands_separator, "").replace(decimal_separator, ".")
        elif normalized.count(",") == 1 and len(normalized.rsplit(",", 1)[1]) <= 2:
            normalized = normalized.replace(",", ".")
        else:
            normalized = normalized.replace(",", "")
        value = normalized
    try:
        result = float(Decimal(str(value)))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("amount must be numeric") from exc
    if not math.isfinite(result) or result <= 0:
        raise ValueError("amount must be a finite number greater than zero")
    return round(result, 2)


def _date(value, epoch, required: bool) -> datetime | None:
    if value is None or value == "":
        if required:
            raise ValueError("date is required")
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return from_excel(value, epoch=epoch)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("date is not a valid Excel date") from exc
    text = str(value).strip()
    for pattern in (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    raise ValueError("date must use a supported date format")


def parse_import_workbook(content: bytes, kind: Literal["transaction", "invoice"]) -> list[dict]:
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise ImportDataValidationError(
            "The workbook could not be read",
            [{"row": None, "column": None, "message": "Invalid .xlsx workbook"}],
        ) from exc

    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    headers = next(rows, None)
    if headers is None:
        raise ImportDataValidationError(
            "The workbook is empty",
            [{"row": 1, "column": None, "message": "Header row is required"}],
        )
    columns = _column_map(headers, kind)

    records: list[dict] = []
    errors: list[dict] = []
    seen_ids: set[str] = set()
    seen_invoice_numbers: set[str] = set()
    seen_transaction_keys: set[tuple] = set()

    for row_number, row in enumerate(rows, start=2):
        if row_number > settings.import_max_rows + 1:
            errors.append(
                {
                    "row": row_number,
                    "column": None,
                    "message": f"Import is limited to {settings.import_max_rows} data rows",
                }
            )
            break
        if all(value is None or str(value).strip() == "" for value in row):
            continue

        try:
            record_id = _text(_value(row, columns, "id"), "id", row_number, max_length=36)
            amount = _amount(_value(row, columns, "amount"))
            if record_id:
                if record_id in seen_ids:
                    raise ValueError("id is duplicated in the file")
                seen_ids.add(record_id)

            if kind == "transaction":
                transaction_date = _date(
                    _value(row, columns, "transaction_date"), workbook.epoch, required=True
                )
                description = _text(
                    _value(row, columns, "description"),
                    "description",
                    row_number,
                    required=True,
                    max_length=2000,
                )
                reference = _text(
                    _value(row, columns, "reference"),
                    "reference",
                    row_number,
                    max_length=255,
                )
                duplicate_key = (
                    transaction_date,
                    amount,
                    description.casefold(),
                    (reference or "").casefold(),
                )
                if duplicate_key in seen_transaction_keys:
                    raise ValueError("transaction is duplicated in the file")
                seen_transaction_keys.add(duplicate_key)
                records.append(
                    {
                        "id": record_id,
                        "transaction_date": transaction_date,
                        "description": description,
                        "amount": amount,
                        "reference": reference,
                    }
                )
            else:
                invoice_number = _text(
                    _value(row, columns, "invoice_number"),
                    "invoice_number",
                    row_number,
                    required=True,
                    max_length=100,
                )
                invoice_key = invoice_number.casefold()
                if invoice_key in seen_invoice_numbers:
                    raise ValueError("invoice_number is duplicated in the file")
                seen_invoice_numbers.add(invoice_key)
                records.append(
                    {
                        "id": record_id,
                        "invoice_number": invoice_number,
                        "invoice_date": _date(
                            _value(row, columns, "invoice_date"),
                            workbook.epoch,
                            required=False,
                        ),
                        "party_name": _text(
                            _value(row, columns, "party_name"),
                            "party_name",
                            row_number,
                            max_length=255,
                        ),
                        "amount": amount,
                    }
                )
        except ValueError as exc:
            errors.append({"row": row_number, "column": None, "message": str(exc)})
            if len(errors) >= 100:
                break

    if not records and not errors:
        errors.append({"row": None, "column": None, "message": "No data rows were found"})
    if errors:
        raise ImportDataValidationError("Spreadsheet data validation failed", errors)
    return records
