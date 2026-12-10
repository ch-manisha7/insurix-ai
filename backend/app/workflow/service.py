
from langgraph.types import Command

from app.workflow.graph import build_insurance_workflow


class InsuranceWorkflowService:

    def __init__(self):
        self.workflow = build_insurance_workflow()

    def start_workflow(
        self,
        project_id: str,
        document_path: str,
        document_name: str,
    ):

        config = {
            "configurable": {
                "thread_id": project_id
            }
        }

        initial_state = {
            "project_id": project_id,
            "document_path": document_path,
            "document_name": document_name,
            "evidence_chunks": [],
            "audit_events": [],
            "retry_count": 0,
            "workflow_status": "running",
            "current_step": "starting",
            "error_message": None,
        }

        result = self.workflow.invoke(
            initial_state,
            config=config,
        )

        snapshot = self.workflow.get_state(config)

        print("\n========== WORKFLOW DEBUG ==========")
        print("Project ID:", project_id)
        print("Result keys:", list(result.keys()))
        print("Current step:", result.get("current_step"))
        print("Workflow status:", result.get("workflow_status"))
        print("Next nodes:", snapshot.next)
        print("Checkpoint values:", list(snapshot.values.keys()))
        print("Snapshot tasks:", snapshot.tasks)

        for task in snapshot.tasks:
            print("Task name:", task.name)
            print("Task interrupts:", task.interrupts)
            print("Task error:", task.error)

        print("===================================\n")

        if snapshot.next == ("human_review",):

            interrupt_data = snapshot.tasks[0].interrupts[0].value

            # Diagnostic 1: Count recommendations in checkpoint.
            checkpoint_recommendations = snapshot.values.get(
                "recommendation_result"
            )

            checkpoint_count = (
                len(checkpoint_recommendations.recommendations)
                if checkpoint_recommendations
                else 0
            )

            # Diagnostic 2: Count recommendations in interrupt.
            interrupt_count = len(
                interrupt_data.get("recommendations", [])
            )

            print("\n========== RECOMMENDATION DEBUG ==========")
            print("Project ID:", project_id)
            print(
                "CHECKPOINT RECOMMENDATION COUNT:",
                checkpoint_count,
            )
            print(
                "INTERRUPT RECOMMENDATION COUNT:",
                interrupt_count,
            )
            print("==========================================\n")

            return {
                "project_id": project_id,
                "status": "awaiting_human_review",
                "current_step": "human_review",
                "interrupt": interrupt_data,
            }

        return self._format_result(result, project_id)

    def submit_review(
        self,
        project_id: str,
        decision: str,
        reviewer_name: str = "Reviewer",
        feedback: str | None = None,
    ):

        if decision not in ("approved", "rejected"):
            raise ValueError(
                "Decision must be approved or rejected."
            )

        config = {
            "configurable": {
                "thread_id": project_id
            }
        }

        result = self.workflow.invoke(
            Command(
                resume={
                    "decision": decision,
                    "reviewer_name": reviewer_name,
                    "feedback": feedback,
                }
            ),
            config=config,
        )

        return self._format_result(result, project_id)

    @staticmethod
    def _format_result(result, project_id):

        if "__interrupt__" in result:
            return {
                "project_id": project_id,
                "status": "awaiting_human_review",
                "interrupt": result["__interrupt__"],
            }

        return {
            "project_id": project_id,
            "status": result.get(
                "workflow_status", "completed"
            ),
            "current_step": result.get("current_step"),
            "result": result,
        }
