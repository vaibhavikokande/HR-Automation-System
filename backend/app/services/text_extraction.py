from io import BytesIO
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document

from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)

# A page whose extracted text is shorter than this is treated as scanned/image-based.
_MIN_TEXT_CHARS_PER_PAGE = 20


def extract_text(filename: str, content: bytes) -> tuple[str, bool]:
    """Extract text from a PDF/DOCX/TXT file. Returns (text, ocr_used).

    Falls back to OCR (pytesseract over rendered page images) for PDFs whose
    pages have little or no embedded text, i.e. scanned/image-based resumes.
    """
    suffix = Path(filename).suffix.lower()

    if suffix == ".txt":
        return content.decode("utf-8", errors="ignore"), False

    if suffix == ".docx":
        document = Document(BytesIO(content))
        return "\n".join(p.text for p in document.paragraphs), False

    if suffix == ".pdf":
        return _extract_pdf_text(content)

    raise AppError(f"Unsupported file type: {suffix}", status_code=400)


def _extract_pdf_text(content: bytes) -> tuple[str, bool]:
    doc = fitz.open(stream=content, filetype="pdf")
    pages_text: list[str] = []
    needs_ocr_pages: list[int] = []

    for i, page in enumerate(doc):
        text = page.get_text().strip()
        if len(text) < _MIN_TEXT_CHARS_PER_PAGE:
            needs_ocr_pages.append(i)
        pages_text.append(text)

    ocr_used = False
    if needs_ocr_pages:
        ocr_used = True
        try:
            import pytesseract
            from PIL import Image

            for i in needs_ocr_pages:
                pix = doc[i].get_pixmap(dpi=300)
                image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                pages_text[i] = pytesseract.image_to_string(image)
        except Exception as exc:  # pragma: no cover - depends on system tesseract install
            logger.warning("ocr_fallback_failed", error=str(exc))

    return "\n".join(pages_text), ocr_used
