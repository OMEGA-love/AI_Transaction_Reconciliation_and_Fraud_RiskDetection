from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from PIL import Image, UnidentifiedImageError

from app.config import settings


class FileValidationError(ValueError):
    pass


SPREADSHEET_MIME_TYPES = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",
    "application/zip",
}

IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/tiff",
    "application/octet-stream",
}

IMAGE_EXTENSIONS_BY_FORMAT = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
    "TIFF": {".tif", ".tiff"},
}

IMAGE_MIME_BY_FORMAT = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "TIFF": "image/tiff",
}


def _safe_filename(filename: str | None) -> str:
    if not filename:
        raise FileValidationError("File name is required")
    if "\x00" in filename or "/" in filename or "\\" in filename:
        raise FileValidationError("File name must not contain a path")
    if filename in {".", ".."} or Path(filename).name != filename:
        raise FileValidationError("Unsafe file name")
    return filename


async def _read_limited(file, max_size: int) -> bytes:
    content = await file.read(max_size + 1)
    if not content:
        raise FileValidationError("The uploaded file is empty")
    if len(content) > max_size:
        raise FileValidationError(
            f"File exceeds the configured limit of {max_size // (1024 * 1024)} MB"
        )
    return content


def _validate_xlsx(
    content: bytes, extension: str, content_type: str, max_compressed_size: int
) -> str:
    if extension != ".xlsx":
        raise FileValidationError("Only .xlsx spreadsheet files are allowed")
    if content_type not in SPREADSHEET_MIME_TYPES:
        raise FileValidationError("The file content type is not a supported spreadsheet")
    if not content.startswith(b"PK"):
        raise FileValidationError("The file content is not a valid .xlsx workbook")
    try:
        with ZipFile(BytesIO(content)) as archive:
            names = set(archive.namelist())
            required_members = {"[Content_Types].xml", "xl/workbook.xml"}
            if not required_members.issubset(names):
                raise FileValidationError("The file content is not a valid .xlsx workbook")
            if any(name.startswith("../") or "/../" in name for name in names):
                raise FileValidationError("The workbook contains unsafe archive paths")
            if len(names) > 10000:
                raise FileValidationError("The workbook archive contains too many files")
            uncompressed_size = sum(info.file_size for info in archive.infolist())
            if uncompressed_size > max_compressed_size * 20:
                raise FileValidationError("The workbook archive expands beyond the safe limit")
    except BadZipFile as exc:
        raise FileValidationError("The file content is not a valid .xlsx workbook") from exc
    return "XLSX"


def _validate_image(content: bytes, extension: str, content_type: str) -> str:
    if extension not in {extension for values in IMAGE_EXTENSIONS_BY_FORMAT.values() for extension in values}:
        raise FileValidationError("Only JPEG, PNG, WEBP, or TIFF images are allowed")
    if content_type not in IMAGE_MIME_TYPES:
        raise FileValidationError("The file content type is not a supported image")
    try:
        with Image.open(BytesIO(content)) as image:
            detected_format = (image.format or "").upper()
            if image.width * image.height > settings.image_max_pixels:
                raise FileValidationError("The image dimensions exceed the configured pixel limit")
            image.verify()
    except FileValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise FileValidationError("The uploaded content is not a valid image") from exc

    allowed_extensions = IMAGE_EXTENSIONS_BY_FORMAT.get(detected_format)
    if not allowed_extensions or extension not in allowed_extensions:
        raise FileValidationError("The file extension does not match the detected image format")
    expected_mime = IMAGE_MIME_BY_FORMAT[detected_format]
    if content_type != "application/octet-stream" and content_type != expected_mime:
        raise FileValidationError("The image content type does not match its detected format")
    return detected_format


async def read_validated_upload(file, kind: str, max_size: int) -> tuple[bytes, str]:
    filename = _safe_filename(getattr(file, "filename", None))
    extension = Path(filename).suffix.lower()
    content_type = (getattr(file, "content_type", None) or "application/octet-stream")
    content_type = content_type.split(";", 1)[0].strip().lower()
    content = await _read_limited(file, max_size)

    if kind == "spreadsheet":
        detected = _validate_xlsx(content, extension, content_type, max_size)
    elif kind == "image":
        detected = _validate_image(content, extension, content_type)
    else:
        raise RuntimeError(f"Unsupported upload validation kind: {kind}")
    return content, detected
