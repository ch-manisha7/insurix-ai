
from app.rag.retriever import InsuranceRetriever
from app.agents.requirement_agent import RequirementExtractionAgent
from app.agents.validation_agent import BusinessRuleValidationAgent
from app.agents.configuration_agent import (
    ConfigurationRecommendationAgent,
)


def main():

    # 1. Load existing FAISS index
    retriever = InsuranceRetriever(index_name="retriever_test")
    retriever.load_existing_index()

    # 2. Retrieve insurance policy evidence
    evidence = retriever.retrieve(
        "Find insurance coverage, eligibility, exclusions, "
        "claims deadline, billing conditions, and deductible rules.",
        top_k=3,
    )

    print(f"\nRetrieved {len(evidence)} evidence chunks.")

    # 3. Extract requirements
    extraction_agent = RequirementExtractionAgent()
    extraction_result = extraction_agent.extract(evidence)

    print("\n========== REQUIREMENT EXTRACTION ==========")
    print(extraction_result.extraction_summary)

    # 4. Validate business rules
    validation_agent = BusinessRuleValidationAgent()
    validation_report = validation_agent.validate(
        extraction_result
    )

    print("\n========== BUSINESS RULE VALIDATION ==========")
    print(f"Valid: {validation_report.is_valid}")
    print(f"Issues: {len(validation_report.issues)}")

    # 5. Generate configuration recommendations
    configuration_agent = ConfigurationRecommendationAgent()

    recommendation_result = configuration_agent.recommend(
        extraction_result=extraction_result,
        validation_report=validation_report,
        evidence_chunks=evidence,
    )

    # 6. Display recommendations
    print("\n========== CONFIGURATION RECOMMENDATIONS ==========")
    print(recommendation_result.summary)

    for index, recommendation in enumerate(
        recommendation_result.recommendations,
        start=1,
    ):
        print(f"\nRecommendation {index}")
        print(f"ID: {recommendation.id}")
        print(f"Requirement ID: {recommendation.requirement_id}")
        print(f"Configuration: {recommendation.configuration_item}")
        print(f"Proposed Value: {recommendation.proposed_value}")
        print(f"Rationale: {recommendation.rationale}")
        print(f"Evidence: {recommendation.evidence}")
        print(f"Sources: {recommendation.source_references}")
        print(
            "Requires Confirmation:",
            recommendation.requires_business_confirmation,
        )
        print(f"Review Status: {recommendation.review_status}")

    print("\n========== JSON OUTPUT ==========")
    print(recommendation_result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
