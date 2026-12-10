
import logging
import pickle

from pathlib import Path
from typing import Dict, List

import faiss
import numpy as np

from sentence_transformers import SentenceTransformer

from app.config import settings


logger = logging.getLogger(__name__)


class InsuranceVectorStore:
    """
    FAISS-based vector store for insurance documents.

    Features:
    - Sentence Transformer embeddings
    - FAISS similarity search
    - Persistent index storage
    - Source metadata preservation
    """

    def __init__(self, index_name="insurance_index"):

        self.model = SentenceTransformer(
            settings.embedding_model
        )

        self.dimension = self.model.get_sentence_embedding_dimension()

        self.storage_dir = Path(settings.vector_dir)
        self.storage_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.index_path = (
            self.storage_dir / f"{index_name}.faiss"
        )

        self.metadata_path = (
            self.storage_dir / f"{index_name}.pkl"
        )

        self.index = faiss.IndexFlatIP(
            self.dimension
        )

        self.metadata: List[Dict] = []

    def add_documents(self, chunks: List[Dict]):
        """
        Generate embeddings and add document chunks.
        """

        if not chunks:
            return

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        embeddings = np.asarray(
            embeddings,
            dtype="float32"
        )

        if embeddings.shape != (
            len(chunks),
            self.dimension
        ):
            raise ValueError(
                "Unexpected embedding dimensions"
            )

        self.index.add(embeddings)

        self.metadata.extend(chunks)

        logger.info(
            "Added %s document chunks to FAISS",
            len(chunks)
        )

    def search(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Retrieve semantically similar document chunks.
        """

        if not query.strip():
            raise ValueError("Search query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if self.index.ntotal == 0:
            return []

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype="float32"
        )

        scores, indices = self.index.search(
            query_embedding,
            min(top_k, self.index.ntotal)
        )

        results = []

        for score, index_position in zip(
            scores[0],
            indices[0]
        ):

            if index_position < 0:
                continue

            result = self.metadata[index_position].copy()

            result["similarity_score"] = float(score)

            results.append(result)

        return results

    def save(self):
        """
        Persist FAISS index and metadata.
        """

        faiss.write_index(
            self.index,
            str(self.index_path)
        )

        with open(
            self.metadata_path,
            "wb"
        ) as file:

            pickle.dump(
                self.metadata,
                file
            )

        logger.info(
            "Vector index saved to %s",
            self.storage_dir
        )

    def load(self):
        """
        Load existing FAISS index and metadata.
        """

        if not self.index_path.exists():
            raise FileNotFoundError(
                "FAISS index does not exist"
            )

        if not self.metadata_path.exists():
            raise FileNotFoundError(
                "FAISS metadata does not exist"
            )

        self.index = faiss.read_index(
            str(self.index_path)
        )

        with open(
            self.metadata_path,
            "rb"
        ) as file:

            self.metadata = pickle.load(file)

        if self.index.ntotal != len(self.metadata):
            raise ValueError(
                "FAISS index and metadata are inconsistent"
            )

        if self.index.d != self.dimension:
            raise ValueError(
                "Embedding model dimension does not match index"
            )

        logger.info(
            "Loaded %s vectors",
            self.index.ntotal
        )
