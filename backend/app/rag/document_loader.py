
import fitz
import logging

from pathlib import Path
from typing import Dict, List


logger = logging.getLogger(__name__)


class DocumentLoader:
    """
    Loads insurance requirement documents.

    Supported formats:
    - PDF
    - TXT
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".txt"}

    def load_document(self, file_path: str) -> Dict:
        """
        Extract text and metadata from a document.
        """

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported document format: {path.suffix}"
            )

        if path.suffix.lower() == ".pdf":
            return self._load_pdf(path)

        return self._load_txt(path)

    def _load_pdf(self, path: Path) -> Dict:
        """
        Extract text from every page of a PDF.
        """

        pages: List[Dict] = []

        try:
            with fitz.open(path) as document:

                for page_number, page in enumerate(document):

                    text = page.get_text("text").strip()

                    if text:
                        pages.append({
                            "page_number": page_number + 1,
                            "text": text
                        })

        except Exception as exc:
            logger.exception("PDF extraction failed")
            raise ValueError(
                f"Could not read PDF: {exc}"
            ) from exc

        if not pages:
            raise ValueError(
                "No extractable text found in PDF. "
                "The document may be scanned and require OCR."
            )

        full_text = "\n\n".join(
            page["text"] for page in pages
        )

        logger.info(
            "Extracted %s pages from %s",
            len(pages),
            path.name
        )

        return {
            "document_name": path.name,
            "document_type": "pdf",
            "total_pages": len(pages),
            "full_text": full_text,
            "pages": pages
        }

    def _load_txt(self, path: Path) -> Dict:
        """
        Extract text from a TXT file.
        """

        try:
            text = path.read_text(
                encoding="utf-8-sig"
            ).strip()

        except UnicodeDecodeError as exc:
            raise ValueError(
                "Text document must use UTF-8 encoding."
            ) from exc

        if not text:
            raise ValueError(
                "The uploaded text document is empty."
            )

        logger.info(
            "Extracted text from %s",
            path.name
        )

        return {
            "document_name": path.name,
            "document_type": "txt",
            "total_pages": 1,
            "full_text": text,
            "pages": [
                {
                    "page_number": 1,
                    "text": text
                }
            ]
        }
