
from app.rag.retriever import InsuranceRetriever
from app.agents.requirement_agent import RequirementExtractionAgent
from app.agents.validation_agent import BusinessRuleValidationAgent
from app.agents.configuration_agent import ConfigurationRecommendationAgent
from app.agents.quality_agent import QualityEvaluationAgent


def main():
    retriever = InsuranceRetriever(index_name="quality_test")

    print("\n========== DOCUMENT INDEXING ==========")

    indexing_result = retriever.index_document(
        file_path="data/sample_policy.txt"
    )

    print("Sample policy indexed successfully.")
    print(indexing_result)
    print("\n========== DOCUMENT RETRIEVAL ==========")

    retrieval_result = retriever.retrieve(
        "Retrieve all insurance policy rules about coverage, "
        "eligibility, exclusions, claims, billing and deductibles.",
        top_k=5,
    )

    print(f"Retrieved {len(retrieval_result)} evidence chunks.")

    # Step 2: Extract requirements.
    print("\n========== REQUIREMENT EXTRACTION ==========")

    requirement_agent = RequirementExtractionAgent()

    extraction_result = requirement_agent.extract(
        evidence_chunks=retrieval_result
    )

    print(
        f"Extracted {len(extraction_result.requirements)} requirements "
    )
    print(f"Summary: {extraction_result.extraction_summary}")

    # Step 3: Validate business rules.
    print("\n========== BUSINESS RULE VALIDATION ==========")

    validation_agent = BusinessRuleValidationAgent()

    validation_report = validation_agent.validate(
        extraction_result=extraction_result
    )

    print(f"Valid: {validation_report.is_valid}")
    print(f"Issues: {len(validation_report.issues)}")

    # Step 4: Generate configuration recommendations.
    print("\n========== CONFIGURATION RECOMMENDATIONS ==========")

    configuration_agent = ConfigurationRecommendationAgent()

    recommendation_result = configuration_agent.recommend(
        extraction_result=extraction_result,
        validation_report=validation_report,
        evidence_chunks=retrieval_result,
    )

    print(
        f"Total recommendations: "
        f"{len(recommendation_result.recommendations)}"
    )

    # Step 5: Evaluate recommendations AND validation report.
    print("\n========== QUALITY EVALUATION ==========")

    quality_agent = QualityEvaluationAgent()

    quality_report = quality_agent.evaluate(
        recommendation_result=recommendation_result,
        validation_report=validation_report,
    )

    print(f"Passed: {quality_report.passed}")
    print(f"Quality Score: {quality_report.score}/100")

    print("\nSupported Recommendations:")
    for item in quality_report.supported_recommendations:
        print(f"- {item}")

    print("\nClarification Required:")
    for item in quality_report.clarification_required:
        print(f"- {item}")

    print("\nUnsupported Recommendations:")
    for item in quality_report.unsupported_recommendations:
        print(f"- {item}")

    print("\nMissing Evidence:")
    for item in quality_report.missing_evidence:
        print(f"- {item}")

    print("\nQuality Issues:")
    for issue in quality_report.issues:
        print(f"- {issue}")

    # Step 6: Verify expected behavior.
    print("\n========== QUALITY ASSERTIONS ==========")

    assert len(recommendation_result.recommendations) == 6, (
        "Expected exactly 6 configuration recommendations."
    )

    assert len(quality_report.supported_recommendations) == 4, (
        "Expected 4 supported recommendations."
    )

    assert len(quality_report.clarification_required) == 2, (
        "Expected 2 recommendations requiring clarification."
    )

    assert len(quality_report.unsupported_recommendations) == 0, (
        "Expected no unsupported recommendations."
    )

    assert quality_report.passed is False, (
        "Quality evaluation should fail because business validation "
        "contains unresolved issues."
    )

    print("All quality evaluation assertions passed.")

    print("\n========== COMPLETE QUALITY REPORT ==========")

    print(quality_report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
