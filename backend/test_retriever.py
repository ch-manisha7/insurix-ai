
from app.rag.retriever import InsuranceRetriever


retriever = InsuranceRetriever(
    index_name="retriever_test",
    chunk_size=200,
    chunk_overlap=40,
)

# Index the sample policy
result = retriever.index_document(
    "data/sample_policy.txt"
)

print("\nDocument indexing result:")
print(result)

# Retrieve insurance evidence
results = retriever.retrieve(
    "What is the deadline for submitting an insurance claim?",
    top_k=2,
)

print("\nRetrieved insurance evidence:")

for item in results:
    print("\nSource:", item["source_reference"])
    print("Similarity:", round(item["similarity_score"], 3))
    print("Evidence:", item["text"])
