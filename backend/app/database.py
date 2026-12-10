
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from app.config import settings


# Database location
DATABASE_PATH = Path(settings.database_path)


def get_connection():
    """
    Creates and returns a SQLite database connection.
    """

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


@contextmanager
def get_db():
    """
    Database connection manager.
    Automatically commits or rolls back transactions.
    """

    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def init_db():
    """
    Creates all required database tables.
    """

    with get_db() as conn:

        # Projects table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                document_name TEXT,
                document_path TEXT,
                status TEXT DEFAULT 'uploaded',
                workflow_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Requirements table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requirements (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT,
                priority TEXT,
                confidence REAL,
                source_reference TEXT,
                source_quote TEXT,
                status TEXT DEFAULT 'extracted',

                FOREIGN KEY(project_id)
                REFERENCES projects(id)
                ON DELETE CASCADE
            )
        """)

        # Configuration recommendations table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recommendations (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                requirement_id TEXT,
                configuration_item TEXT NOT NULL,
                proposed_value TEXT,
                rationale TEXT,
                evidence TEXT,
                quality_status TEXT DEFAULT 'pending',
                review_status TEXT DEFAULT 'pending',
                reviewer_feedback TEXT,
                reviewer_name TEXT,
                reviewed_at TIMESTAMP,

                FOREIGN KEY(project_id)
                REFERENCES projects(id)
                ON DELETE CASCADE,

                FOREIGN KEY(requirement_id)
                REFERENCES requirements(id)
                ON DELETE SET NULL
            )
        """)

        # Audit events table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                agent_name TEXT,
                execution_status TEXT,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(project_id)
                REFERENCES projects(id)
                ON DELETE CASCADE
            )
        """)

        # Indexes for faster queries
        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_requirements_project
            ON requirements(project_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_recommendations_project
            ON recommendations(project_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_audit_project
            ON audit_events(project_id)
        """)

    print("Insurix AI database initialized successfully.")


if __name__ == "__main__":
    init_db()
