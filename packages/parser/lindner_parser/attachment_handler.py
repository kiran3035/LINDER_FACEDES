"""Attachment handler - routes attachments to the right parser."""

from __future__ import annotations

from dataclasses import dataclass

from lindner_logging import get_logger
from .pdf_parser import PDFParser

logger = get_logger(__name__)


@dataclass
class AttachmentParseResult:
    url: str
    filename: str
    content_type: str
    text: str = ""
    size_bytes: int = 0
    parse_error: str | None = None


class AttachmentHandler:
    """Routes downloaded attachments to appropriate parsers and returns text."""

    def __init__(self, enable_ocr: bool = False) -> None:
        self._pdf_parser = PDFParser(enable_ocr=enable_ocr)

    def parse(self, content: bytes, url: str, content_type: str = "") -> AttachmentParseResult:
        """
        Parse attachment content and extract text.

        Args:
            content: Raw file bytes
            url: Source URL of the attachment
            content_type: HTTP Content-Type header value

        Returns:
            AttachmentParseResult with extracted text
        """
        filename = url.split("/")[-1].split("?")[0]
        result = AttachmentParseResult(
            url=url,
            filename=filename,
            content_type=content_type,
            size_bytes=len(content),
        )

        # Determine file type
        lower_url = url.lower()
        lower_ct = content_type.lower()

        if "pdf" in lower_ct or lower_url.endswith(".pdf"):
            pdf_result = self._pdf_parser.parse(content)
            result.text = pdf_result.text
            result.parse_error = pdf_result.error

        elif any(lower_url.endswith(ext) for ext in [".docx", ".doc"]):
            result.text = self._parse_docx(content)

        elif any(lower_url.endswith(ext) for ext in [".xlsx", ".xls"]):
            result.text = self._parse_xlsx(content)

        elif "text" in lower_ct or lower_url.endswith(".txt"):
            try:
                result.text = content.decode("utf-8", errors="replace")[:50000]
            except Exception as exc:
                result.parse_error = str(exc)

        else:
            logger.debug("Unsupported attachment type", extra={"url": url, "ct": content_type})

        return result

    def _parse_docx(self, content: bytes) -> str:
        """Extract text from DOCX using python-docx."""
        try:
            import io
            import docx
            doc = docx.Document(io.BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())[:50000]
        except ImportError:
            logger.warning("python-docx not installed; skipping DOCX extraction")
            return ""
        except Exception as exc:
            logger.warning("DOCX parse failed", extra={"error": str(exc)})
            return ""

    def _parse_xlsx(self, content: bytes) -> str:
        """Extract text from XLSX using openpyxl."""
        try:
            import io
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            rows: list[str] = []
            for sheet in wb.worksheets:
                for row in sheet.iter_rows(values_only=True, max_row=200):
                    row_text = " | ".join(str(v) for v in row if v is not None)
                    if row_text.strip():
                        rows.append(row_text)
            return "\n".join(rows)[:20000]
        except ImportError:
            logger.warning("openpyxl not installed; skipping XLSX extraction")
            return ""
        except Exception as exc:
            logger.warning("XLSX parse failed", extra={"error": str(exc)})
            return ""
