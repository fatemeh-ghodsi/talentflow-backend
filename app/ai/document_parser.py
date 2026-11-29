"""Text extraction helpers for common resume formats."""
from io import BytesIO
from pathlib import Path

MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def extract_text(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a PDF, DOCX or TXT file.")
    if not content:
        raise ValueError("The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise ValueError("The uploaded file exceeds the 5 MB limit.")

    if extension == ".txt":
        text = content.decode("utf-8-sig", errors="replace")
    elif extension == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("Install resume parsing dependencies from requirements-ai.txt") from exc
        reader = PdfReader(BytesIO(content))
        text = "\\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("Install resume parsing dependencies from requirements-ai.txt") from exc
        document = Document(BytesIO(content))
        text = "\\n".join(paragraph.text for paragraph in document.paragraphs)

    cleaned = "\\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not cleaned:
        raise ValueError("No readable text found. Scanned PDFs need OCR, which is not enabled yet.")
    return cleaned
