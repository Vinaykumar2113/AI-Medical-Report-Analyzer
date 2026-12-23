"""Turn an uploaded PDF or image into plain text."""
import io

import pypdfium2
import pytesseract
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .config import MAX_PDF_PAGES


class ExtractionError(Exception):
    """The file could not be read. The message is safe to show to the user."""


def _ocr(image: Image.Image) -> str:
    try:
        # psm 6 treats the page as one block, which keeps table rows on one line.
        return pytesseract.image_to_string(image.convert("L"), config="--psm 6")
    except pytesseract.TesseractNotFoundError:
        raise ExtractionError("Scanned files need Tesseract OCR, which is not installed on the server.")


def extract_text(data: bytes) -> tuple[str, str]:
    """Return (text, method), where method is "text" or "ocr"."""
    if data.startswith(b"%PDF"):
        return _from_pdf(data)
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ExtractionError("Upload a PDF, PNG or JPG file.")
    return _ocr(image), "ocr"


def _from_pdf(data: bytes) -> tuple[str, str]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ExtractionError("This PDF is password protected.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ExtractionError(f"PDFs can have at most {MAX_PDF_PAGES} pages.")
        text = "\n".join(page.extract_text(extraction_mode="layout") or "" for page in reader.pages)
    except PyPdfError:
        raise ExtractionError("This PDF is damaged and could not be read.")
    if len(text.strip()) >= 30:
        return text, "text"
    # Almost no text means the pages are scans, so render them and run OCR.
    try:
        document = pypdfium2.PdfDocument(data)
        return "\n".join(_ocr(page.render(scale=300 / 72).to_pil()) for page in document), "ocr"
    except pypdfium2.PdfiumError:
        raise ExtractionError("This PDF is damaged and could not be read.")
