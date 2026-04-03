import io
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader

from app.core.config import get_settings
from app.core.exceptions import AppException


ALLOWED_CONTENT_TYPES = {
    ".pdf": {"application/pdf", "application/octet-stream"},
    ".txt": {"text/plain", "application/octet-stream"},
}


async def extract_text_from_upload(file: UploadFile) -> str:
    settings = get_settings()
    extension = Path(file.filename or "").suffix.lower()
    if extension not in settings.resume_extensions:
        raise AppException("Only PDF and TXT resumes are supported.", error_code="unsupported_file_type")

    content = await file.read()
    if not content:
        raise AppException("Uploaded file is empty.", error_code="empty_file")
    if len(content) > settings.max_upload_size_bytes:
        raise AppException("Uploaded file exceeds the maximum allowed size.", error_code="file_too_large")

    content_types = ALLOWED_CONTENT_TYPES.get(extension, set())
    if file.content_type and content_types and file.content_type not in content_types:
        raise AppException("Uploaded file content type does not match the supported file type.", error_code="invalid_content_type")

    if extension == ".pdf":
        if not content.startswith(b"%PDF"):
            raise AppException("Uploaded PDF file is malformed.", error_code="invalid_pdf_signature")
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)
    else:
        text = content.decode("utf-8", errors="ignore")

    extracted = text.strip()
    if not extracted:
        raise AppException("Unable to extract text from the uploaded resume.", error_code="parse_failure")

    return extracted
