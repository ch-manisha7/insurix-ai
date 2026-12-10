
import sqlite3
from pathlib import Path

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt

from app.workflow.state import InsuranceWorkflowState
from app.workflow.nodes import InsuranceWorkflowNodes


# ============================================================
# CHECKPOINT DATABASE
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

CHECKPOINT_DB_PATH = DATA_DIR / "workflow_checkpoints.sqlite"


# Keep the connection alive for the lifetime of the application.
checkpoint_connection = sqlite3.connect(
    str(CHECKPOINT_DB_PATH),
    check_same_thread=False,
    timeout=30,
)

checkpointer = SqliteSaver(checkpoint_connection)
checkpointer.setup()


# ============================================================
# BUILD INSURANCE WORKFLOW
# ============================================================

def build_insurance_workflow():

    nodes = InsuranceWorkflowNodes()

    workflow = StateGraph(InsuranceWorkflowState)

    # --------------------------------------------------------
    # AGENT NODES
    # --------------------------------------------------------

    workflow.add_node(
        "retrieve_documents",
        nodes.retrieve_documents,
    )

    workflow.add_node(
        "extract_requirements",
        nodes.extract_requirements,
    )

    workflow.add_node(
        "validate_requirements",
        nodes.validate_requirements,
    )

    workflow.add_node(
        "recommend_configuration",
        nodes.recommend_configuration,
    )

    workflow.add_node(
        "evaluate_quality",
        nodes.evaluate_quality,
    )

    # --------------------------------------------------------
    # HUMAN REVIEW NODE
    # --------------------------------------------------------

    def human_review(state: InsuranceWorkflowState) -> dict:

        review_result = interrupt({
            "message": "Human approval is required.",
            "project_id": state["project_id"],
            "recommendations": [
                recommendation.model_dump(mode="json")
                for recommendation in
                state["recommendation_result"].recommendations
            ],
            "quality_report": (
                state["quality_report"].model_dump(mode="json")
            ),
        })

        decision = review_result.get("decision")

        if decision not in ("approved", "rejected"):
            raise ValueError(
                "Review decision must be approved or rejected."
            )

        return {
            "review_decision": decision,
            "reviewer_name": review_result.get(
                "reviewer_name", "Reviewer"
            ),
            "reviewer_feedback": review_result.get("feedback"),
            "workflow_status": decision,
            "current_step": "human_review",
        }

    workflow.add_node(
        "human_review",
        human_review,
    )

    # --------------------------------------------------------
    # AUDIT NODES
    # --------------------------------------------------------

    # Each workflow stage gets its own audit node.
    # This ensures that every important action is recorded.

    workflow.add_node(
        "audit_document_retrieval",
        lambda state: nodes.log_audit(
            state, "DOCUMENT_RETRIEVAL"
        ),
    )

    workflow.add_node(
        "audit_requirement_extraction",
        lambda state: nodes.log_audit(
            state, "REQUIREMENT_EXTRACTION"
        ),
    )

    workflow.add_node(
        "audit_business_rule_validation",
        lambda state: nodes.log_audit(
            state, "BUSINESS_RULE_VALIDATION"
        ),
    )

    workflow.add_node(
        "audit_configuration_recommendation",
        lambda state: nodes.log_audit(
            state, "CONFIGURATION_RECOMMENDATION"
        ),
    )

    workflow.add_node(
        "audit_quality_evaluation",
        lambda state: nodes.log_audit(
            state, "QUALITY_EVALUATION"
        ),
    )

    workflow.add_node(
        "audit_human_review",
        lambda state: nodes.log_audit(
            state, "HUMAN_REVIEW"
        ),
    )

    # --------------------------------------------------------
    # WORKFLOW CONNECTIONS
    # --------------------------------------------------------

    workflow.set_entry_point("retrieve_documents")

    # Document retrieval -> Audit
    workflow.add_edge(
        "retrieve_documents",
        "audit_document_retrieval",
    )

    workflow.add_edge(
        "audit_document_retrieval",
        "extract_requirements",
    )

    # Requirement extraction -> Audit
    workflow.add_edge(
        "extract_requirements",
        "audit_requirement_extraction",
    )

    workflow.add_edge(
        "audit_requirement_extraction",
        "validate_requirements",
    )

    # Business rule validation -> Audit
    workflow.add_edge(
        "validate_requirements",
        "audit_business_rule_validation",
    )

    workflow.add_edge(
        "audit_business_rule_validation",
        "recommend_configuration",
    )

    # Configuration recommendation -> Audit
    workflow.add_edge(
        "recommend_configuration",
        "audit_configuration_recommendation",
    )

    workflow.add_edge(
        "audit_configuration_recommendation",
        "evaluate_quality",
    )

    # Quality evaluation -> Audit
    workflow.add_edge(
        "evaluate_quality",
        "audit_quality_evaluation",
    )

    workflow.add_edge(
        "audit_quality_evaluation",
        "human_review",
    )

    # Human review -> Audit
    workflow.add_edge(
        "human_review",
        "audit_human_review",
    )

    workflow.add_edge(
        "audit_human_review",
        END,
    )

    # --------------------------------------------------------
    # COMPILE WITH PERSISTENT CHECKPOINTING
    # --------------------------------------------------------

    return workflow.compile(
        checkpointer=checkpointer,
    )
