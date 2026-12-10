
from app.agents.requirement_agent import RequirementExtractionAgent
from app.rag.retriever import InsuranceRetriever


retriever = InsuranceRetriever(
    index_name="retriever_test"
)

retriever.load_existing_index()

evidence = retriever.retrieve(
    "Explain the insurance coverage, eligibility, exclusions, "
    "claims deadline, billing conditions, and missing rules.",
    top_k=3,
)

print("\nRetrieved", len(evidence), "evidence chunks.")

agent = RequirementExtractionAgent()
result = agent.extract(evidence)

print("\n========== EXTRACTION SUMMARY ==========")
print(result.extraction_summary)

print("\n========== EXTRACTED REQUIREMENTS ==========")

for index, requirement in enumerate(result.requirements, start=1):
    print(f"\n{index}. {requirement.description}")
    print("ID:", requirement.id)
    print("Category:", requirement.category)
    print("Priority:", requirement.priority)
    print("Confidence:", requirement.confidence)
    print("Source:", requirement.source_reference)

    if requirement.category == "general":
        print("Type: Potential missing business rule")

print("\nRequirement extraction completed.")
