
from typing import Optional

from app.models.schemas import (
    RecommendationResult,
    QualityReport,
    ValidationReport,
    QualityStatus,
)


class QualityEvaluationAgent:
    """
    Deterministic quality evaluation for insurance configuration
    recommendations.

    Evaluates:
    - Typed configuration values
    - Supporting policy evidence
    - Business confirmation requirements
    - Business-rule validation issues
    - Individual recommendation quality statuses
    """

    def evaluate(
        self,
        recommendation_result: RecommendationResult,
        validation_report: Optional[ValidationReport] = None,
    ) -> QualityReport:

        recommendations = recommendation_result.recommendations

        supported = []
        unsupported = []
        clarification_required = []
        missing_evidence = []
        issues = []

        total_recommendations = len(recommendations)

        for recommendation in recommendations:

            configuration_item = recommendation.configuration_item
            configuration_value = recommendation.configuration_value
            evidence = recommendation.evidence or []
            requires_confirmation = (
                recommendation.requires_business_confirmation
            )

            # Case 1: Missing value requiring business confirmation.
            if configuration_value is None and requires_confirmation:

                recommendation.quality_status = QualityStatus.NEEDS_REVIEW

                clarification_required.append(configuration_item)
                continue

            # Case 2: Missing value without confirmation requirement.
            if configuration_value is None:

                recommendation.quality_status = QualityStatus.FAILED

                unsupported.append(configuration_item)

                issues.append(
                    f"{configuration_item}: No typed configuration "
                    "value is available and business confirmation "
                    "has not been requested."
                )

                continue

            # Case 3: Concrete value without supporting evidence.
            if not evidence:

                recommendation.quality_status = QualityStatus.FAILED

                unsupported.append(configuration_item)
                missing_evidence.append(configuration_item)

                issues.append(
                    f"{configuration_item}: A configuration value "
                    "exists but has no supporting policy evidence."
                )

                continue

            # Case 4: Concrete value with supporting evidence.
            recommendation.quality_status = QualityStatus.PASSED

            supported.append(configuration_item)

        # Remove duplicates while preserving order.
        supported = list(dict.fromkeys(supported))
        unsupported = list(dict.fromkeys(unsupported))
        clarification_required = list(
            dict.fromkeys(clarification_required)
        )
        missing_evidence = list(dict.fromkeys(missing_evidence))

        # Include business-rule validation findings.
        validation_passed = True

        if validation_report is not None:

            validation_passed = validation_report.is_valid

            validation_categories = [
                (
                    "missing_information",
                    validation_report.missing_information,
                ),
                ("ambiguity", validation_report.ambiguities),
                ("conflict", validation_report.conflicts),
                ("dependency", validation_report.dependencies),
            ]

            for category, findings in validation_categories:

                for finding in findings:
                    issues.append(
                        f"Validation [{category}]: {finding}"
                    )

            for validation_issue in validation_report.issues:

                issues.append(
                    f"Validation [{validation_issue.severity.value}] "
                    f"{validation_issue.issue_type}: "
                    f"{validation_issue.description}"
                )

        # Remove duplicate issue messages.
        issues = list(dict.fromkeys(issues))

        # Calculate score based on supported recommendations.
        if total_recommendations > 0:
            score = (
                len(supported) / total_recommendations
            ) * 100
        else:
            score = 0.0

        score = round(score, 2)

        # Determine overall quality result.
        passed = (
            total_recommendations > 0
            and not unsupported
            and not missing_evidence
            and validation_passed
        )

        return QualityReport(
            passed=passed,
            score=score,
            supported_recommendations=supported,
            unsupported_recommendations=unsupported,
            clarification_required=clarification_required,
            missing_evidence=missing_evidence,
            issues=issues,
        )
