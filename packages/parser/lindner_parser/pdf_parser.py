"""
PDF parser - extracts text from PDF attachments.

Uses pdfminer.six for text extraction (no cost, no external API).
OCR via pytesseract is supported behind ENABLE_OCR=true flag.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from lindner_logging import get_logger

logger = get_logger(__name__)

MAX_PDF_PAGES = 50  # Cap to control processing time
MAX_TEXT_LENGTH = 100_000  # Characters


@dataclass
class PDFParseResult:
    text: str = ""
    page_count: int = 0
    truncated: bool = False
    error: str | None = None


class PDFParser:
    """
    Extracts text from PDF bytes using pdfminer.six.

    OCR fallback is available when enable_ocr=True (requires pytesseract
    and Tesseract to be installed in the container).
    """

    def __init__(self, enable_ocr: bool = False) -> None:
        self._enable_ocr = enable_ocr

    def parse(self, pdf_bytes: bytes) -> PDFParseResult:
        """
        Extract text from PDF bytes.

        Args:
            pdf_bytes: Raw PDF file content

        Returns:
            PDFParseResult with extracted text
        """
        result = PDFParseResult()

        try:
            text = self._extract_with_pdfminer(pdf_bytes)
            result.text = text[:MAX_TEXT_LENGTH]
            result.truncated = len(text) > MAX_TEXT_LENGTH

            # If no text extracted and OCR is enabled, try OCR
            if not text.strip() and self._enable_ocr:
                logger.info("PDF has no extractable text, attempting OCR")
                text = self._extract_with_ocr(pdf_bytes)
                result.text = text[:MAX_TEXT_LENGTH]

        except Exception as exc:
            logger.error("PDF parse failed", extra={"error": str(exc)})
            result.error = str(exc)

        return result

    def _extract_with_pdfminer(self, pdf_bytes: bytes) -> str:
        """Extract text using pdfminer.six."""
        try:
            from pdfminer.high_level import extract_text
        except ImportError:
            logger.warning("pdfminer.six not installed; skipping PDF extraction")
            return ""

        try:
            text = extract_text(io.BytesIO(pdf_bytes), maxpages=MAX_PDF_PAGES)
            return text or ""
        except Exception as exc:
            logger.warning("pdfminer extraction failed", extra={"error": str(exc)})
            return ""

    def _extract_with_ocr(self, pdf_bytes: bytes) -> str:
        """Extract text from PDF pages using OCR (pytesseract + pdf2image)."""
        try:
            import pytesseract
            from pdf2image import convert_from_bytes
        except ImportError:
            logger.warning("OCR dependencies not installed (pytesseract, pdf2image)")
            return ""

        try:
            images = convert_from_bytes(pdf_bytes, first_page=1, last_page=MAX_PDF_PAGES)
            texts = []
            for img in images:
                text = pytesseract.image_to_string(img, config="--psm 6")
                texts.append(text)
            return "\n".join(texts)
        except Exception as exc:
            logger.error("OCR extraction failed", extra={"error": str(exc)})
            return ""
