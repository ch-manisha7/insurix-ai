
from pathlib import Path
from typing import Any

from app.rag.document_loader import DocumentLoader
from app.rag.text_splitter import DocumentChunker
from app.rag.vector_store import InsuranceVectorStore


class InsuranceRetriever:
    """
    Handles insurance document ingestion and semantic retrieval.
    """

    def __init__(
        self,
        index_name: str = "insurance_index",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        self.loader = DocumentLoader()
        self.chunker = DocumentChunker(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self.vector_store = InsuranceVectorStore(
            index_name=index_name
        )

    def index_document(self, file_path: str) -> dict[str, Any]:
        """
        Load, split, embed, and save an insurance document.
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        document = self.loader.load_document(str(path))
        chunks = self.chunker.split_document(document)

        if not chunks:
            raise ValueError("No text chunks were generated.")

        self.vector_store.add_documents(chunks)
        self.vector_store.save()

        return {
            "document_name": document["document_name"],
            "total_pages": document["total_pages"],
            "total_chunks": len(chunks),
            "index_name": self.vector_store.index_path.stem,
            "status": "indexed",
        }

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Retrieve the most relevant insurance evidence.
        """
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        return self.vector_store.search(
            query=query.strip(),
            top_k=top_k,
        )

    def load_existing_index(self) -> None:
        """
        Load a previously saved FAISS index.
        """
        self.vector_store.load()
