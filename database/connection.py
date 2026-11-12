# =========================================================
# OPRIA BUSINESS NETWORK
# Database Connection
# database/connection.py
# =========================================================

import sqlite3

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional, Sequence


# =========================================================
# CONFIGURATION
# =========================================================

# Importamos la configuración central de la aplicación.
# DATABASE_PATH y DATABASE_TIMEOUT se definirán en config.py.

from config import DATABASE_PATH, DATABASE_TIMEOUT


SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


# =========================================================
# DATABASE PATH
# =========================================================

def get_database_path() -> Path:
    """
    Returns the configured database path.
    """

    return Path(DATABASE_PATH).expanduser().resolve()


def database_exists() -> bool:
    """
    Checks whether the SQLite database file exists.
    """

    return get_database_path().is_file()


# =========================================================
# CONNECTION
# =========================================================

def get_connection() -> sqlite3.Connection:
    """
    Creates and returns a SQLite database connection.

    Configuration:
    - SQLite Row factory.
    - Foreign keys enabled.
    - Busy timeout enabled.
    - Thread sharing enabled for Streamlit compatibility.
    """

    db_path = get_database_path()

    # Create database directory if necessary.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        database=str(db_path),
        timeout=float(DATABASE_TIMEOUT),
        check_same_thread=False
    )

    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints.
    connection.execute("PRAGMA foreign_keys = ON;")

    # Configure SQLite busy timeout.
    timeout_ms = int(float(DATABASE_TIMEOUT) * 1000)

    connection.execute(
        f"PRAGMA busy_timeout = {timeout_ms};"
    )

    return connection


# =========================================================
# CONNECTION CONTEXT MANAGER
# =========================================================

@contextmanager
def database_connection():
    """
    Provides a managed database connection.

    Automatically:
    - Commits successful transactions.
    - Rolls back failed transactions.
    - Closes the connection.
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


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def initialize_database() -> None:
    """
    Initializes the database using database/schema.sql.

    This function:
    - Checks that schema.sql exists.
    - Executes the complete SQL schema.
    - Verifies foreign key integrity.

    It must not be called inside an active business transaction.
    """

    if not SCHEMA_PATH.is_file():
        raise FileNotFoundError(
            f"Database schema not found: {SCHEMA_PATH}"
        )

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    if not schema_sql.strip():
        raise ValueError(
            "The database schema file is empty."
        )

    connection = get_connection()

    try:
        # Backwards-compatible, data-preserving migration for the existing
        # MVP database: optional organization linkage on membership requests
        # and approval/publish timestamps on moderated events. These nullable
        # columns do not rewrite or delete existing records.
        existing_tables = {
            row["name"] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        compatibility_columns = {
            "users": {"registration_type": "TEXT"},
            "membership_requests": {"organization_id": "TEXT"},
            "events": {
                "approved_by": "TEXT",
                "approved_at": "TEXT",
                "published_at": "TEXT",
            },
        }
        for table, additions in compatibility_columns.items():
            if table not in existing_tables:
                continue
            columns = {
                row["name"] for row in connection.execute(
                    f"PRAGMA table_info({table})"
                ).fetchall()
            }
            for column, column_type in additions.items():
                if column not in columns:
                    connection.execute(
                        f"ALTER TABLE {table} ADD COLUMN {column} {column_type}"
                    )

        # executescript manages its own transaction boundaries.
        connection.executescript(schema_sql)

        # Backfill the registration type of accounts created before the
        # column existed, using their original application.
        connection.execute(
            """
            UPDATE users SET registration_type = CASE
                WHEN EXISTS (SELECT 1 FROM membership_requests mr
                             WHERE mr.user_id = users.id
                               AND mr.organization_id IS NOT NULL)
                    THEN 'organization'
                WHEN EXISTS (SELECT 1 FROM membership_requests mr
                             WHERE mr.user_id = users.id
                               AND mr.requested_plan = 'business')
                    THEN 'business'
                ELSE 'individual'
            END
            WHERE registration_type IS NULL
              AND NOT EXISTS (SELECT 1 FROM user_admin_roles ar
                              WHERE ar.user_id = users.id)
            """
        )
        connection.commit()

        # Validate foreign key integrity.
        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check;"
        ).fetchall()

        if foreign_key_errors:
            details = [
                dict(row) for row in foreign_key_errors
            ]

            raise RuntimeError(
                "Database foreign key validation failed: "
                f"{details}"
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# DATABASE VALIDATION
# =========================================================

def check_database() -> bool:
    """
    Checks whether the database is accessible and initialized.

    Returns:
        True if the database is valid.

    Raises:
        RuntimeError if required tables are missing or
        foreign key integrity fails.
    """

    if not database_exists():
        raise RuntimeError(
            "Database file does not exist. "
            "Run initialize_database() first."
        )

    required_tables = {
        "users",
        "user_profiles",
        "organizations",
        "organization_members",
        "user_admin_roles",
        "membership_plans",
        "user_memberships",
        "organization_memberships",
        "organization_member_benefits",
        "membership_requests",
        "resources",
        "resource_purchases",
        "connection_requests",
        "introduction_requests",
        "projects",
        "project_applications",
        "events",
        "challenges",
        "challenge_proposals",
        "opria_projects",
        "event_registrations",
        "membership_payments",
        "founding_activities",
        "notifications",
        "audit_logs"
    }

    with database_connection() as connection:

        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table';
            """
        ).fetchall()

        existing_tables = {
            row["name"] for row in rows
        }

        missing_tables = required_tables - existing_tables

        if missing_tables:
            raise RuntimeError(
                "Database is missing required tables: "
                f"{sorted(missing_tables)}"
            )

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check;"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError(
                "Database contains foreign key violations."
            )

    return True


# =========================================================
# QUERY EXECUTION
# =========================================================

def execute_query(
    query: str,
    parameters: Sequence[Any] = (),
    fetchone: bool = False,
    fetchall: bool = False
) -> Optional[Any]:
    """
    Executes a SQL query.

    Args:
        query:
            SQL statement.

        parameters:
            Query parameters.

        fetchone:
            Returns one result row.

        fetchall:
            Returns all result rows.

    Returns:
        One row, a list of rows, or None.

    Notes:
        This helper commits write operations automatically.
        Use database_connection() directly for transactions
        involving multiple SQL statements.
    """

    if fetchone and fetchall:
        raise ValueError(
            "fetchone and fetchall cannot both be True."
        )

    with database_connection() as connection:

        cursor = connection.execute(
            query,
            parameters
        )

        if fetchone:
            return cursor.fetchone()

        if fetchall:
            return cursor.fetchall()

        return None


# =========================================================
# DATABASE INFORMATION
# =========================================================

def get_database_info() -> dict:
    """
    Returns basic database information.
    """

    with database_connection() as connection:

        version = connection.execute(
            "SELECT sqlite_version() AS version;"
        ).fetchone()

        tables = connection.execute(
            """
            SELECT COUNT(*) AS total
            FROM sqlite_master
            WHERE type = 'table';
            """
        ).fetchone()

        return {
            "database_path": str(get_database_path()),
            "database_exists": database_exists(),
            "sqlite_version": version["version"],
            "total_tables": tables["total"]
        }


# =========================================================
# END OF DATABASE CONNECTION
# =========================================================