
from app.rag.document_loader import DocumentLoader
from app.rag.text_splitter import DocumentChunker
from app.rag.vector_store import InsuranceVectorStore


# Load sample insurance document
loader = DocumentLoader()

document = loader.load_document(
    "data/sample_policy.txt"
)


# Split into chunks
chunker = DocumentChunker(
    chunk_size=200,
    chunk_overlap=40
)

chunks = chunker.split_document(document)


# Create vector store
vector_store = InsuranceVectorStore(
    index_name="test_insurance"
)


# Generate embeddings and index documents
vector_store.add_documents(chunks)


# Search
results = vector_store.search(
    "What is the deadline for submitting an insurance claim?",
    top_k=2
)


print("\nRetrieved insurance evidence:\n")

for result in results:

    print("Chunk:", result["chunk_id"])

    print("Source:", result["source_reference"])

    print("Similarity:", round(
        result["similarity_score"], 4
    ))

    print("Text:", result["text"])

    print("-" * 60)


# Save index
vector_store.save()

print("\nFAISS indexing and search completed.")
