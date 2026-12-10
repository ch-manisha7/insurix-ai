
from app.models.schemas import (
    ConfigurationRecommendation,
    ReviewRequest,
    ReviewResponse,
    ReviewStatus,
)


class HumanReviewAgent:
    """
    Processes human decisions on configuration recommendations.
    Supported decisions: APPROVED and REJECTED.
    """

    def review(
        self,
        project_id: str,
        recommendation: ConfigurationRecommendation,
        review_request: ReviewRequest,
    ) -> ReviewResponse:

        if not project_id.strip():
            raise ValueError("Project ID cannot be empty.")

        if review_request.decision == ReviewStatus.PENDING:
            raise ValueError(
                "A review decision must be APPROVED or REJECTED."
            )

        if review_request.decision == ReviewStatus.APPROVED:
            recommendation.review_status = ReviewStatus.APPROVED

            message = (
                f"Recommendation '{recommendation.configuration_item}' "
                "has been approved."
            )

        elif review_request.decision == ReviewStatus.REJECTED:
            recommendation.review_status = ReviewStatus.REJECTED

            message = (
                f"Recommendation '{recommendation.configuration_item}' "
                "has been rejected."
            )

        else:
            raise ValueError("Unsupported review decision.")

        return ReviewResponse(
            project_id=project_id,
            decision=review_request.decision,
            message=message,
            feedback=review_request.feedback,
        )
