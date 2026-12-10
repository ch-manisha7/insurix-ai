
import json
from datetime import datetime, timezone

from app.database import get_connection


class AuditAgent:

    def log_event(
        self,
        project_id: str,
        event_type: str,
        agent_name: str,
        execution_status: str,
        details: dict | None = None,
    ) -> dict:

        if not project_id.strip():
            raise ValueError("Project ID cannot be empty.")

        if not event_type.strip():
            raise ValueError("Event type cannot be empty.")

        if not agent_name.strip():
            raise ValueError("Agent name cannot be empty.")

        if not execution_status.strip():
            raise ValueError("Execution status cannot be empty.")

        event_details = json.dumps(details or {})

        created_at = datetime.now(timezone.utc).isoformat()

        connection = get_connection()

        try:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO audit_events (
                    project_id,
                    event_type,
                    agent_name,
                    execution_status,
                    details,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    event_type,
                    agent_name,
                    execution_status,
                    event_details,
                    created_at,
                ),
            )

            event_id = cursor.lastrowid
            connection.commit()

            return {
                "id": event_id,
                "project_id": project_id,
                "event_type": event_type,
                "agent_name": agent_name,
                "execution_status": execution_status,
                "details": details or {},
                "created_at": created_at,
            }

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
