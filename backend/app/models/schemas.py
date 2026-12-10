
from enum import Enum
from typing import Optional, List, Union

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    StrictBool,
    StrictInt,
    StrictFloat,
    StrictStr,
)


# -----------------------------------------
# ENUMS
# -----------------------------------------

class ProjectStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    REVIEW_PENDING = "review_pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"


class RequirementCategory(str, Enum):
    COVERAGE = "coverage"
    ELIGIBILITY = "eligibility"
    EXCLUSION = "exclusion"
    CLAIMS = "claims"
    BILLING = "billing"
    INTEGRATION = "integration"
    GENERAL = "general"


class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class QualityStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    NEEDS_REVIEW = "needs_review"


class ConfigurationOperator(str, Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    LESS_THAN = "less_than"
    LESS_THAN_OR_EQUAL = "less_than_or_equal"
    GREATER_THAN = "greater_than"
    GREATER_THAN_OR_EQUAL = "greater_than_or_equal"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    EXISTS = "exists"


class ConfigurationDataType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    PERCENTAGE = "percentage"
    CURRENCY = "currency"
    DATE = "date"
    OBJECT = "object"
    ARRAY = "array"


# -----------------------------------------
# PROJECT SCHEMAS
# -----------------------------------------

class ProjectCreate(BaseModel):
    name: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Insurance implementation project name"
    )


class ProjectResponse(BaseModel):
    id: str
    name: str
    document_name: Optional[str] = None
    status: ProjectStatus
    created_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# -----------------------------------------
# REQUIREMENT SCHEMAS
# -----------------------------------------

class Requirement(BaseModel):
    id: str

    description: str = Field(..., min_length=5)

    category: RequirementCategory

    priority: Priority

    confidence: float = Field(..., ge=0.0, le=1.0)

    source_reference: Optional[str] = None

    source_quote: Optional[str] = None

    dependencies: List[str] = Field(default_factory=list)


class RequirementExtractionResult(BaseModel):
    requirements: List[Requirement] = Field(default_factory=list)

    extraction_summary: str = ""

    model_config = ConfigDict(extra="forbid")


# -----------------------------------------
# BUSINESS VALIDATION SCHEMAS
# -----------------------------------------

class ValidationIssue(BaseModel):
    requirement_id: Optional[str] = None

    issue_type: str

    description: str

    severity: Priority

    suggested_question: Optional[str] = None


class ValidationReport(BaseModel):
    is_valid: bool

    issues: List[ValidationIssue] = Field(default_factory=list)

    missing_information: List[str] = Field(default_factory=list)

    ambiguities: List[str] = Field(default_factory=list)

    conflicts: List[str] = Field(default_factory=list)

    dependencies: List[str] = Field(default_factory=list)


# -----------------------------------------
# CONFIGURATION RECOMMENDATION SCHEMAS
# -----------------------------------------

class ConfigurationRecommendation(BaseModel):
    id: str

    requirement_id: Optional[str] = None

    configuration_item: str

    # Existing field retained for backward compatibility.
    proposed_value: Optional[str] = None

    # New structured configuration fields.
    operator: Optional[ConfigurationOperator] = Field(
        default=None,
        description="Comparison operator used by the configuration rule."
    )

    data_type: ConfigurationDataType = Field(
        default=ConfigurationDataType.STRING,
        description="Expected data type of the configuration value."
    )

    configuration_value: Optional[
        Union[StrictBool, StrictInt, StrictFloat, StrictStr]
    ] = Field(
        default=None,
        description="Typed configuration value."
    )

    rationale: str

    evidence: List[str] = Field(default_factory=list)

    source_references: List[str] = Field(default_factory=list)

    requires_business_confirmation: bool = False

    quality_status: QualityStatus = QualityStatus.NEEDS_REVIEW

    review_status: ReviewStatus = ReviewStatus.PENDING


class RecommendationResult(BaseModel):
    recommendations: List[
        ConfigurationRecommendation
    ] = Field(default_factory=list)

    summary: str = ""

    model_config = ConfigDict(extra="forbid")


# -----------------------------------------
# QUALITY EVALUATION SCHEMAS
# -----------------------------------------

class QualityReport(BaseModel):
    passed: bool

    score: float = Field(..., ge=0.0, le=100.0)

    supported_recommendations: List[str] = Field(
        default_factory=list
    )

    unsupported_recommendations: List[str] = Field(
        default_factory=list
    )

    clarification_required: List[str] = Field(
        default_factory=list
    )

    missing_evidence: List[str] = Field(
        default_factory=list
    )

    issues: List[str] = Field(default_factory=list)


# -----------------------------------------
# HUMAN REVIEW SCHEMAS
# -----------------------------------------

class ReviewRequest(BaseModel):
    decision: ReviewStatus

    feedback: Optional[str] = Field(
        default=None,
        max_length=2000
    )

    reviewer_name: str = Field(
        default="Reviewer",
        min_length=1,
        max_length=100
    )


class ReviewResponse(BaseModel):
    project_id: str

    decision: ReviewStatus

    message: str

    feedback: Optional[str] = None


# -----------------------------------------
# AUDIT EVENT SCHEMAS
# -----------------------------------------

class AuditEvent(BaseModel):
    id: Optional[int] = None

    project_id: str

    event_type: str

    agent_name: Optional[str] = None

    execution_status: Optional[str] = None

    details: Optional[str] = None

    created_at: Optional[str] = None


# -----------------------------------------
# PROJECT DETAIL RESPONSE
# -----------------------------------------

class ProjectDetailResponse(BaseModel):
    id: str

    name: str

    status: ProjectStatus

    requirements: List[Requirement] = Field(
        default_factory=list
    )

    recommendations: List[
        ConfigurationRecommendation
    ] = Field(default_factory=list)

    validation_report: Optional[ValidationReport] = None

    quality_report: Optional[QualityReport] = None
