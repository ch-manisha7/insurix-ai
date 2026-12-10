
import os
import uuid
import json

from datetime import datetime, timezone
from enum import Enum

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.database import get_connection
from app.workflow.service import InsuranceWorkflowService


router = APIRouter(prefix="/api", tags=["Insurance Projects"])

workflow_service = InsuranceWorkflowService()


# ============================================================
# REQUEST MODELS
# ============================================================

class ReviewSubmission(BaseModel):
    decision: str
    reviewer_name: str = "Reviewer"
    feedback: str | None = Field(default=None, max_length=2000)


# ============================================================
# SERIALIZATION HELPERS
# ============================================================

def serialize_value(value):
    """Convert workflow data into JSON-serializable Python values."""

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if isinstance(value, Enum):
        return value.value

    if isinstance(value, dict):
        return {
            key: serialize_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [serialize_value(item) for item in value]

    return value


def json_text(value):
    """Convert structured values into database-compatible text."""

    if value is None:
        return None

    if isinstance(value, str):
        return value

    return json.dumps(serialize_value(value))


# ============================================================
# SAVE WORKFLOW RESULTS
# ============================================================

def save_workflow_results(project_id: str, state: dict):
    """Persist extracted requirements and recommendations."""

    extraction = state.get("extraction_result")
    recommendation_result = state.get("recommendation_result")

    connection = get_connection()

    try:
        connection.execute(
            "DELETE FROM requirements WHERE project_id = ?",
            (project_id,),
        )

        connection.execute(
            "DELETE FROM recommendations WHERE project_id = ?",
            (project_id,),
        )

        # Save extracted requirements.
        if extraction:
            for requirement in extraction.requirements:
                connection.execute(
                    """
                    INSERT INTO requirements (
                        id,
                        project_id,
                        description,
                        category,
                        priority,
                        confidence,
                        source_reference,
                        source_quote,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        requirement.id,
                        project_id,
                        requirement.description,
                        serialize_value(requirement.category),
                        serialize_value(requirement.priority),
                        requirement.confidence,
                        json_text(requirement.source_reference),
                        requirement.source_quote,
                        "extracted",
                    ),
                )

        # Save configuration recommendations.
        if recommendation_result:
            for recommendation in recommendation_result.recommendations:
                connection.execute(
                    """
                    INSERT INTO recommendations (
                        id,
                        project_id,
                        requirement_id,
                        configuration_item,
                        proposed_value,
                        rationale,
                        evidence,
                        quality_status,
                        review_status,
                        reviewer_feedback,
                        reviewer_name,
                        reviewed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        recommendation.id,
                        project_id,
                        recommendation.requirement_id,
                        recommendation.configuration_item,
                        json_text(recommendation.proposed_value),
                        recommendation.rationale,
                        json_text(recommendation.evidence),
                        serialize_value(recommendation.quality_status),
                        serialize_value(recommendation.review_status),
                        None,
                        None,
                        None,
                    ),
                )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ============================================================
# SAVE WORKFLOW STATE
# ============================================================

def save_workflow_state(project_id: str, state: dict, status: str):
    """Save the complete workflow state and project status."""

    serialized_state = serialize_value(state)

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE projects
            SET status = ?,
                workflow_data = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                json.dumps(serialized_state),
                datetime.now(timezone.utc).isoformat(),
                project_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()


# ============================================================
# GET WORKFLOW STATE
# ============================================================

def get_workflow_state(project_id: str):
    """Read the latest LangGraph checkpoint."""

    config = {
        "configurable": {
            "thread_id": project_id
        }
    }

    snapshot = workflow_service.workflow.get_state(config)

    return snapshot.values


# ============================================================
# 1. UPLOAD POLICY DOCUMENT
# ============================================================

@router.post("/projects/upload")
async def upload_policy(file: UploadFile = File(...)):

    allowed_extensions = {".pdf", ".txt"}

    document_name = os.path.basename(file.filename or "policy_document")
    extension = os.path.splitext(document_name)[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported.",
        )

    os.makedirs(settings.upload_dir, exist_ok=True)

    project_id = str(uuid.uuid4())

    document_path = os.path.join(
        settings.upload_dir,
        f"{project_id}_{document_name}",
    )

    try:
        with open(document_path, "wb") as buffer:
            while chunk := await file.read(1024 * 1024):
                buffer.write(chunk)

        now = datetime.now(timezone.utc).isoformat()

        connection = get_connection()

        try:
            connection.execute(
                """
                INSERT INTO projects (
                    id, name, document_name, document_path,
                    status, workflow_data, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    document_name,
                    document_name,
                    document_path,
                    "uploaded",
                    "{}",
                    now,
                    now,
                ),
            )

            connection.commit()

        finally:
            connection.close()

        return {
            "project_id": project_id,
            "document_name": document_name,
            "status": "uploaded",
            "message": "Insurance policy uploaded successfully.",
        }

    except Exception as exc:

        if os.path.exists(document_path):
            os.remove(document_path)

        raise HTTPException(
            status_code=500,
            detail=f"Document upload failed: {str(exc)}",
        )

    finally:
        await file.close()


# ============================================================
# 2. PROCESS POLICY DOCUMENT
# ============================================================

@router.post("/projects/{project_id}/process")
def process_project(project_id: str):

    connection = get_connection()

    try:
        project = connection.execute(
            "SELECT * FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

    finally:
        connection.close()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    try:
        result = workflow_service.start_workflow(
            project_id=project_id,
            document_path=project["document_path"],
            document_name=project["document_name"],
        )

        state = get_workflow_state(project_id)

        save_workflow_results(project_id, state)

        save_workflow_state(
            project_id,
            state,
            result["status"],
        )

        return result

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed: {str(exc)}",
        )


# ============================================================
# 3. HUMAN REVIEW / APPROVAL
# ============================================================

@router.post("/projects/{project_id}/review")
def submit_review(
    project_id: str,
    request: ReviewSubmission,
):

    connection = get_connection()

    try:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

    finally:
        connection.close()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    try:
        result = workflow_service.submit_review(
            project_id=project_id,
            decision=request.decision,
            reviewer_name=request.reviewer_name,
            feedback=request.feedback,
        )

        state = get_workflow_state(project_id)

        reviewed_at = datetime.now(timezone.utc).isoformat()

        connection = get_connection()

        try:
            connection.execute(
                """
                UPDATE recommendations
                SET review_status = ?,
                    reviewer_feedback = ?,
                    reviewer_name = ?,
                    reviewed_at = ?
                WHERE project_id = ?
                """,
                (
                    request.decision,
                    request.feedback,
                    request.reviewer_name,
                    reviewed_at,
                    project_id,
                ),
            )

            connection.execute(
                """
                UPDATE projects
                SET status = ?,
                    workflow_data = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    request.decision,
                    json.dumps(serialize_value(state)),
                    reviewed_at,
                    project_id,
                ),
            )

            connection.commit()

        finally:
            connection.close()

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Review submission failed: {str(exc)}",
        )


# ============================================================
# 4. GET PROJECT DETAILS
# ============================================================

@router.get("/projects/{project_id}")
def get_project(project_id: str):

    connection = get_connection()

    try:
        project = connection.execute(
            "SELECT * FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return dict(project)

    finally:
        connection.close()


# ============================================================
# 5. GET PROJECT AUDIT HISTORY
# ============================================================

@router.get("/projects/{project_id}/audit")
def get_project_audit_trail(project_id: str):
    """
    Retrieve the audit history for a specific insurance project.
    """

    connection = get_connection()

    try:
        project = connection.execute(
            "SELECT id, document_name FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        rows = connection.execute(
            """
            SELECT
                id,
                project_id,
                event_type,
                agent_name,
                execution_status,
                details,
                created_at
            FROM audit_events
            WHERE project_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (project_id,),
        ).fetchall()

        events = []

        for row in rows:
            event = dict(row)

            try:
                event["details"] = json.loads(
                    event["details"] or "{}"
                )
            except (json.JSONDecodeError, TypeError):
                event["details"] = {
                    "raw_details": event["details"]
                }

            events.append(event)

        return {
            "project_id": project_id,
            "document_name": project["document_name"],
            "total_events": len(events),
            "events": events,
        }

    finally:
        connection.close()
