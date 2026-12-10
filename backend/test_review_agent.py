
from app.agents.review_agent import HumanReviewAgent
from app.models.schemas import (
    ConfigurationRecommendation,
    ReviewRequest,
    ReviewStatus,
)


agent = HumanReviewAgent()

# Create a sample recommendation
recommendation = ConfigurationRecommendation(
    id="REC-001",
    configuration_item="coverage.accidental_damage",
    proposed_value="true",
    rationale="The policy explicitly covers accidental vehicle damage.",
    evidence=[
        "The policy covers accidental damage to the insured vehicle."
    ],
)

# Create a human approval request
review_request = ReviewRequest(
    decision=ReviewStatus.APPROVED,
    feedback="Verified against the policy document.",
    reviewer_name="Insurance Reviewer",
)

# Process the review
response = agent.review(
    project_id="PROJECT-001",
    recommendation=recommendation,
    review_request=review_request,
)

print("Review Response:")
print(response.model_dump())

print("\nUpdated Recommendation Status:")
print(recommendation.review_status)
