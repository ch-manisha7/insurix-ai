
import json
import uuid
from datetime import datetime, timezone

from app.agents.audit_agent import AuditAgent
from app.database import get_connection, init_db


# Initialize database tables
init_db()

connection = get_connection()

# Create a temporary project for the audit event
project_id = f"TEST-{uuid.uuid4().hex[:8]}"
now = datetime.now(timezone.utc).isoformat()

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
            "Audit Agent Test",
            "sample_policy.txt",
            "data/sample_policy.txt",
            "created",
            "{}",
            now,
            now,
        ),
    )
    connection.commit()
finally:
    connection.close()


# Create an audit event
agent = AuditAgent()

event = agent.log_event(
    project_id=project_id,
    event_type="REQUIREMENT_EXTRACTION",
    agent_name="RequirementExtractionAgent",
    execution_status="SUCCESS",
    details={
        "requirements_extracted": 5,
        "document": "sample_policy.txt",
    },
)

print("Created Audit Event:")
print(event)


# Retrieve the event from SQLite
connection = get_connection()

try:
    row = connection.execute(
        "SELECT * FROM audit_events WHERE id = ?",
        (event["id"],),
    ).fetchone()

    print("\nRetrieved Audit Event:")
    print(dict(row))

    print("\nParsed Event Details:")
    print(json.loads(row["details"]))

finally:
    connection.close()
