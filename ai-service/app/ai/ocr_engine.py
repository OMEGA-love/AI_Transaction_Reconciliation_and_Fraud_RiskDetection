import os
import re
from pathlib import Path

import pytesseract
from PIL import Image, ImageEnhance, ImageFilter


tesseract_cmd = os.getenv("TESSERACT_CMD", "").strip()
if tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd


def preprocess_image(image_path: str | Path) -> Image.Image:
    with Image.open(image_path) as source:
        image = source.convert("L")
    return ImageEnhance.Contrast(image).enhance(2).filter(ImageFilter.SHARPEN)


def read_text(image_path: str | Path) -> str:
    return pytesseract.image_to_string(preprocess_image(image_path), lang="vie+eng")


def extract_invoice_number(text: str) -> str | None:
    patterns = (
        r"(?:S[ốo0ô6]\s*(?:h[oó]a\s*[dđ][oơ]n|H[DĐ])|invoice(?:\s*no)?|H[DĐ])\s*[:#\-]?\s*([A-Z0-9][A-Z0-9._/-]{1,99})",
        r"\b(INV[-_/]?[A-Z0-9]{2,96})\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip().upper()
    return None


def extract_invoice_date(text: str) -> str | None:
    match = re.search(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b", text)
    return match.group(0) if match else None


def _parse_amount(value: str) -> int:
    digits = re.sub(r"[^0-9]", "", value)
    return int(digits) if digits else 0


def extract_amount(text: str) -> int:
    total_patterns = (
        r"(?:t[ổôo]ng\s*(?:ti[ềe]n|c[ộo]ng|thanh\s*to[aá]n)|amount\s*due|total)\s*[:\-]?\s*(?:VND|VNĐ|₫)?\s*([\d., ]+)",
        r"(?:thanh\s*to[aá]n)\s*[:\-]?\s*(?:VND|VNĐ|₫)?\s*([\d., ]+)",
    )
    for pattern in total_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount = _parse_amount(match.group(1))
            if amount > 0:
                return amount

    candidates = [
        _parse_amount(value)
        for value in re.findall(r"(?<!\d)\d{1,3}(?:[., ]\d{3})+(?!\d)", text)
    ]
    return max(candidates, default=0)


def extract_party_name(text: str) -> str | None:
    lines = [line.strip(" +\t") for line in text.splitlines() if line.strip()]
    label = re.compile(
        r"^(?:nh[aà]\s*cung\s*c[ấa]p|supplier|vendor)\s*[:\-]?\s*(.+)$",
        re.IGNORECASE,
    )
    for line in lines:
        match = label.match(line)
        if match and match.group(1).strip():
            return match.group(1).strip()

    keywords = ("công ty", "cong ty", "company", "winmart", "wincommerce")
    for line in lines:
        if any(keyword in line.casefold() for keyword in keywords):
            return line
    return lines[0] if lines else None


def extract_invoice_data(image_path: str | Path) -> dict:
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    text = read_text(path)
    return {
        "invoice_number": extract_invoice_number(text),
        "invoice_date": extract_invoice_date(text),
        "party_name": extract_party_name(text),
        "amount": extract_amount(text),
        "raw_text": text,
    }


def extract_invoice(image_path: str | Path) -> dict:
    return extract_invoice_data(image_path)
