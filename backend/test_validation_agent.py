
from app.agents.requirement_agent import RequirementExtractionAgent
from app.agents.validation_agent import BusinessRuleValidationAgent
from app.rag.retriever import InsuranceRetriever


def main():
    # Load the previously created FAISS index
    retriever = InsuranceRetriever(index_name="retriever_test")
    retriever.load_existing_index()

    # Retrieve relevant insurance policy evidence
    evidence = retriever.retrieve(
        "Explain insurance coverage, eligibility, exclusions, "
        "claims deadline, billing conditions, and deductible rules.",
        top_k=3,
    )

    print(f"\nRetrieved {len(evidence)} evidence chunks.")

    # Extract insurance requirements
    extraction_agent = RequirementExtractionAgent()
    extraction_result = extraction_agent.extract(evidence)

    print("\n========== REQUIREMENT EXTRACTION ==========")
    print(extraction_result.extraction_summary)

    # Validate extracted business rules
    validation_agent = BusinessRuleValidationAgent()
    report = validation_agent.validate(extraction_result)

    print("\n========== VALIDATION REPORT ==========")
    print(report.model_dump_json(indent=2))

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Valid: {report.is_valid}")
    print(f"Issues: {len(report.issues)}")
    print(f"Missing information: {report.missing_information}")
    print(f"Ambiguities: {report.ambiguities}")
    print(f"Conflicts: {report.conflicts}")
    print(f"Dependencies: {report.dependencies}")


if __name__ == "__main__":
    main()
