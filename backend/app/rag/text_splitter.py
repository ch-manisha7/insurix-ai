
import re
import logging

from typing import Dict, List


logger = logging.getLogger(__name__)


class DocumentChunker:
    """
    Splits insurance documents into smaller chunks.

    Preserves:
    - Document name
    - Page number
    - Chunk ID
    - Source references
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):

        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _clean_text(self, text: str) -> str:
        """
        Normalize extracted document text.
        """

        text = text.replace("\x00", " ")

        text = re.sub(
            r"[ \t]+",
            " ",
            text
        )

        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text
        )

        return text.strip()

    def _split_text(self, text: str) -> List[str]:
        """
        Split text using character-based windows
        with overlap.
        """

        text = self._clean_text(text)

        if not text:
            return []

        chunks = []

        start = 0
        text_length = len(text)

        while start < text_length:

            end = min(
                start + self.chunk_size,
                text_length
            )

            # Prefer a natural sentence or paragraph boundary.
            if end < text_length:

                boundary = max(
                    text.rfind("\n\n", start, end),
                    text.rfind(". ", start, end),
                    text.rfind("\n", start, end)
                )

                minimum_boundary = start + int(
                    self.chunk_size * 0.5
                )

                if boundary >= minimum_boundary:
                    end = boundary + 1

            chunk = text[start:end].strip()

            if chunk:
                chunks.append(chunk)

            if end >= text_length:
                break

            next_start = end - self.chunk_overlap

            # Ensure progress even for unusual input.
            start = max(start + 1, next_start)

        return chunks

    def split_document(
        self,
        document: Dict
    ) -> List[Dict]:
        """
        Split a loaded document into chunks.

        Uses page-level splitting to preserve
        accurate source references.
        """

        document_name = document.get(
            "document_name",
            "unknown_document"
        )

        pages = document.get("pages", [])

        if not pages:
            raise ValueError(
                "Document does not contain page information"
            )

        all_chunks = []

        chunk_counter = 1

        for page in pages:

            page_number = page["page_number"]

            page_text = page["text"]

            text_chunks = self._split_text(
                page_text
            )

            for chunk_text in text_chunks:

                chunk = {
                    "chunk_id": f"CHUNK-{chunk_counter:04d}",

                    "document_name": document_name,

                    "page_number": page_number,

                    "source_reference": (
                        f"{document_name}, "
                        f"Page {page_number}"
                    ),

                    "text": chunk_text
                }

                all_chunks.append(chunk)

                chunk_counter += 1

        logger.info(
            "Created %s chunks from %s",
            len(all_chunks),
            document_name
        )

        return all_chunks
