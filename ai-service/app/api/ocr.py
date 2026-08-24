import logging
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.ai.ocr_engine import extract_invoice
from app.config import settings
from app.validation.files import FileValidationError, read_validated_upload


router = APIRouter(prefix="/api/ocr", tags=["OCR"])
logger = logging.getLogger(__name__)


@router.post("/invoice")
async def upload_invoice(file: UploadFile = File(...)):
    try:
        content, detected_format = await read_validated_upload(
            file, "image", settings.image_upload_bytes
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    upload_directory = settings.upload_directory / "invoice"
    upload_directory.mkdir(parents=True, exist_ok=True)
    suffix = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp",
        "TIFF": ".tiff",
    }[detected_format]

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=suffix, dir=upload_directory, delete=False
        ) as temporary_file:
            temporary_file.write(content)
            temporary_path = Path(temporary_file.name)

        result = extract_invoice(str(temporary_path))
        return {"message": "OCR invoice success", "data": result}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Invoice OCR failed")
        raise HTTPException(
            status_code=422, detail="The invoice image could not be processed"
        ) from exc
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
