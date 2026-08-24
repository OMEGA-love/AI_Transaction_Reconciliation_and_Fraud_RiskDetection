from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import Workbook

from app.validation.imports import ImportDataValidationError, parse_import_workbook


def workbook_bytes(headers, rows) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def test_transaction_import_validates_and_normalizes_rows():
    content = workbook_bytes(
        ["date", "description", "amount", "reference"],
        [[datetime(2026, 8, 23), "Thanh toán hóa đơn", "1,250.50", "REF-001"]],
    )
    records = parse_import_workbook(content, "transaction")
    assert records[0]["amount"] == 1250.5
    assert records[0]["transaction_date"] == datetime(2026, 8, 23)
    assert records[0]["reference"] == "REF-001"


def test_import_rejects_missing_header_and_dirty_rows():
    missing_header = workbook_bytes(
        ["description", "amount"], [["Missing date", 100]]
    )
    with pytest.raises(ImportDataValidationError) as header_error:
        parse_import_workbook(missing_header, "transaction")
    assert any(
        error["column"] == "transaction_date" for error in header_error.value.errors
    )

    duplicate_invoice = workbook_bytes(
        ["invoice_number", "amount"], [["INV-1", 100], ["INV-1", 200]]
    )
    with pytest.raises(ImportDataValidationError) as duplicate_error:
        parse_import_workbook(duplicate_invoice, "invoice")
    assert "duplicated" in duplicate_error.value.errors[0]["message"]
