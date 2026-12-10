
from app.workflow.state import InsuranceWorkflowState

from app.rag.retriever import InsuranceRetriever

from app.agents.requirement_agent import RequirementExtractionAgent
from app.agents.validation_agent import BusinessRuleValidationAgent
from app.agents.configuration_agent import ConfigurationRecommendationAgent
from app.agents.quality_agent import QualityEvaluationAgent
from app.agents.audit_agent import AuditAgent


class InsuranceWorkflowNodes:

    def __init__(self):
        self.requirement_agent = RequirementExtractionAgent()
        self.validation_agent = BusinessRuleValidationAgent()
        self.configuration_agent = ConfigurationRecommendationAgent()
        self.quality_agent = QualityEvaluationAgent()
        self.audit_agent = AuditAgent()

    def retrieve_documents(
        self,
        state: InsuranceWorkflowState,
    ) -> dict:

        project_id = state["project_id"]

        # Create a separate FAISS index for each insurance project.
        project_index_name = f"insurance_{project_id}"

        project_retriever = InsuranceRetriever(
            index_name=project_index_name
        )

        result = project_retriever.index_document(
            state["document_path"]
        )

        evidence = project_retriever.retrieve(
            "Extract all insurance policy rules, coverage, "
            "eligibility, exclusions, claims, billing, and "
            "missing business rules.",
            top_k=5,
        )

        return {
            "indexing_result": result,
            "evidence_chunks": evidence,
            "current_step": "document_retrieval",
        }

    def extract_requirements(
        self,
        state: InsuranceWorkflowState,
    ) -> dict:

        result = self.requirement_agent.extract(
            state["evidence_chunks"]
        )

        return {
            "extraction_result": result,
            "current_step": "requirement_extraction",
        }

    def validate_requirements(
        self,
        state: InsuranceWorkflowState,
    ) -> dict:

        result = self.validation_agent.validate(
            state["extraction_result"]
        )

        return {
            "validation_report": result,
            "current_step": "business_rule_validation",
        }

    def recommend_configuration(
        self,
        state: InsuranceWorkflowState,
    ) -> dict:

        result = self.configuration_agent.recommend(
            extraction_result=state["extraction_result"],
            validation_report=state["validation_report"],
            evidence_chunks=state["evidence_chunks"],
        )

        return {
            "recommendation_result": result,
            "current_step": "configuration_recommendation",
        }

    def evaluate_quality(
        self,
        state: InsuranceWorkflowState,
    ) -> dict:

        # Keep the recommendation result from the workflow state.
        recommendation_result = state["recommendation_result"]

        # Evaluate quality and update individual recommendation statuses.
        quality_report = self.quality_agent.evaluate(
            recommendation_result=recommendation_result,
            validation_report=state["validation_report"],
        )

        # Return both updated recommendations and the quality report.
        return {
            "recommendation_result": recommendation_result,
            "quality_report": quality_report,
            "current_step": "quality_evaluation",
        }
    
    def log_audit(
        self,
        state: InsuranceWorkflowState,
        event_type: str | None = None,
    ) -> dict:

        project_id = state["project_id"]
        current_step = state.get("current_step", "unknown")

        # Use the explicitly supplied event type.
        # Otherwise, derive it from the current workflow step.
        audit_event_type = (
            event_type or current_step
        ).upper()

        event = self.audit_agent.log_event(
            project_id=project_id,
            event_type=audit_event_type,
            agent_name="InsuranceWorkflow",
            execution_status="SUCCESS",
            details={
                "workflow_step": current_step,
                "workflow_status": state.get(
                    "workflow_status", "running"
                ),
                "document_name": state.get("document_name"),
            },
        )

        return {
            "audit_events": state.get("audit_events", []) + [event],
            "current_step": current_step,
        }

