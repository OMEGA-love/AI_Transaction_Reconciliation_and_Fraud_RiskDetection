from app.ai.ocr_engine import (
    extract_amount,
    extract_invoice_number,
    extract_party_name,
)


def test_ocr_extracts_ascii_invoice_fields_used_by_bootstrap_data():
    text = """HOA DON GIA TRI GIA TANG
So hoa don: INV001
Nha cung cap: CONG TY ACME
Tong tien: 14.500.000 VND
"""
    assert extract_invoice_number(text) == "INV001"
    assert extract_party_name(text) == "CONG TY ACME"
    assert extract_amount(text) == 14_500_000
