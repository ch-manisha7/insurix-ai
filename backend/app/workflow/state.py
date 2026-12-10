
from typing import TypedDict, Optional, List, Dict, Any

from app.models.schemas import (
    RequirementExtractionResult,
    ValidationReport,
    RecommendationResult,
    QualityReport,
)


class InsuranceWorkflowState(TypedDict, total=False):

    # Project information
    project_id: str
    document_path: str
    document_name: str

    # Document retrieval
    evidence_chunks: List[Dict[str, Any]]
    indexing_result: Dict[str, Any]

    # Agent outputs
    extraction_result: Optional[RequirementExtractionResult]
    validation_report: Optional[ValidationReport]
    recommendation_result: Optional[RecommendationResult]
    quality_report: Optional[QualityReport]

    # Human review
    review_decision: Optional[str]
    reviewer_name: Optional[str]
    reviewer_feedback: Optional[str]

    # Workflow tracking
    current_step: str
    workflow_status: str
    retry_count: int
    error_message: Optional[str]

    # Audit tracking
    audit_events: List[Dict[str, Any]]
