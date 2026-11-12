# =========================================================
# OPRIA BUSINESS NETWORK
# Database Seed
# database/seed.py
# =========================================================

import os
import uuid
import bcrypt
from collections.abc import Mapping

from config import (
    PASSWORD_MIN_LENGTH,
    PASSWORD_MAX_BYTES,
    PASSWORD_HASH_ROUNDS,
    initialize_directories
)

from database.connection import (
    initialize_database,
    database_connection,
    check_database
)


# =========================================================
# DEFAULT MEMBERSHIP PLANS
# =========================================================

DEFAULT_PLANS = [
    {
        "id": "plan_base",
        "code": "base",
        "name": "Base Member",
        "description": (
            "Free access to the OPRIA Business Network."
        ),
        "price": 0,
        "currency": "USD",
        "billing_period": "free"
    },
    {
        "id": "plan_business",
        "code": "business",
        "name": "Business Partner",
        "description": (
            "Advanced business networking and collaboration."
        ),
        "price": 0,
        "currency": "USD",
        "billing_period": "monthly"
    },
    {
        "id": "plan_executive",
        "code": "executive",
        "name": "Executive Partner",
        "description": (
            "Premium executive networking and selected opportunities."
        ),
        "price": 0,
        "currency": "USD",
        "billing_period": "monthly"
    }
]


# =========================================================
# UTILITIES
# =========================================================

def generate_id() -> str:
    """
    Generates a UUID string for TEXT primary keys.
    """

    return str(uuid.uuid4())


# =========================================================
# SEED MEMBERSHIP PLANS
# =========================================================

def seed_membership_plans() -> int:
    """
    Inserts the default membership plans if they do not exist.

    Existing plans are preserved.

    Returns:
        Number of plans inserted.
    """

    inserted = 0

    with database_connection() as connection:

        for plan in DEFAULT_PLANS:

            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO membership_plans (
                    id,
                    code,
                    name,
                    description,
                    price,
                    currency,
                    billing_period,
                    is_active
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 1);
                """,
                (
                    plan["id"],
                    plan["code"],
                    plan["name"],
                    plan["description"],
                    plan["price"],
                    plan["currency"],
                    plan["billing_period"]
                )
            )

            inserted += cursor.rowcount

    return inserted


# =========================================================
# CREATE INITIAL SUPERADMIN
# =========================================================

def create_initial_superadmin(secrets: Mapping[str, str] | None = None) -> str:
    """
    Creates the initial OPRIA superadmin.

    Required environment variables:
        BOOTSTRAP_ADMIN_EMAIL
        BOOTSTRAP_ADMIN_PASSWORD

    Optional:
        BOOTSTRAP_ADMIN_NAME

    Security rules:
        - New administrator is created as active.
        - Email is marked as verified.
        - Password is hashed with bcrypt.
        - Existing users are never promoted automatically.
        - Existing administrator accounts are preserved.

    Returns:
        A message describing the result.
    """

    secrets = secrets if secrets is not None else {}
    email = secrets.get(
        "BOOTSTRAP_ADMIN_EMAIL", os.getenv("BOOTSTRAP_ADMIN_EMAIL", "")
    ).strip().lower()
    password = secrets.get(
        "BOOTSTRAP_ADMIN_PASSWORD", os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    )
    full_name = secrets.get(
        "BOOTSTRAP_ADMIN_NAME", os.getenv("BOOTSTRAP_ADMIN_NAME", "OPRIA Administrator")
    ).strip()

    # -----------------------------------------------------
    # Check bootstrap credentials
    # -----------------------------------------------------

    if not email and not password:
        return (
            "Superadmin not created: "
            "BOOTSTRAP_ADMIN_EMAIL and "
            "BOOTSTRAP_ADMIN_PASSWORD are not configured."
        )

    if not email or not password:
        raise ValueError(
            "Both BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are required."
        )

    if "@" not in email:
        raise ValueError(
            "BOOTSTRAP_ADMIN_EMAIL is not a valid email address."
        )

    if len(password) < 12:
        raise ValueError(
            "The initial administrator password must contain "
            "at least 12 characters."
        )

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > PASSWORD_MAX_BYTES:
        raise ValueError(
            f"The administrator password cannot exceed "
            f"{PASSWORD_MAX_BYTES} UTF-8 bytes when using bcrypt."
        )

    if not full_name:
        raise ValueError(
            "BOOTSTRAP_ADMIN_NAME cannot be empty."
        )

    # -----------------------------------------------------
    # Check whether the email already exists
    # -----------------------------------------------------

    with database_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing_user = connection.execute(
            """
            SELECT id, email, status
            FROM users
            WHERE email = ?;
            """,
            (email,)
        ).fetchone()

        if existing_user:

            existing_admin_role = connection.execute(
                """
                SELECT id, role
                FROM user_admin_roles
                WHERE user_id = ?
                  AND role = 'superadmin';
                """,
                (existing_user["id"],)
            ).fetchone()

            if existing_admin_role:
                return (
                    "Superadmin already exists. "
                    "No changes were made."
                )

            raise RuntimeError(
                "The bootstrap email already belongs to an existing "
                "user who does not have the superadmin role. "
                "No privileges have been changed. "
                "Use a different bootstrap email or assign the role "
                "through an authorized administrative process."
            )

        # -------------------------------------------------
        # Hash password
        # -------------------------------------------------

        password_hash = bcrypt.hashpw(
            password_bytes,
            bcrypt.gensalt(
                rounds=PASSWORD_HASH_ROUNDS
            )
        ).decode("utf-8")

        user_id = generate_id()
        admin_role_id = generate_id()

        # -------------------------------------------------
        # Create administrator account
        # -------------------------------------------------

        connection.execute(
            """
            INSERT INTO users (
                id,
                email,
                password_hash,
                full_name,
                status,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, 'active',
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            );
            """,
            (
                user_id,
                email,
                password_hash,
                full_name
            )
        )

        # -------------------------------------------------
        # Assign superadmin role
        # -------------------------------------------------

        connection.execute(
            """
            INSERT INTO user_admin_roles (
                id,
                user_id,
                role,
                created_at
            )
            VALUES (
                ?, ?, 'superadmin',
                CURRENT_TIMESTAMP
            );
            """,
            (
                admin_role_id,
                user_id
            )
        )

    return (
        f"Initial superadmin created successfully: {email}"
    )


# =========================================================
# MAIN SEED PROCESS
# =========================================================

def run_seed() -> None:
    """
    Executes the complete database preparation process.

    Order:
        1. Initialize application directories.
        2. Initialize database schema.
        3. Validate database.
        4. Insert default membership plans.
        5. Create initial superadmin if configured.
    """

    print("\n")
    print("=" * 55)
    print("OPRIA BUSINESS NETWORK")
    print("DATABASE INITIALIZATION")
    print("=" * 55)

    # -----------------------------------------------------
    # 1. Initialize directories
    # -----------------------------------------------------

    print("\n[1/5] Initializing directories...")

    initialize_directories()

    print("Directories initialized.")

    # -----------------------------------------------------
    # 2. Initialize database
    # -----------------------------------------------------

    print("\n[2/5] Initializing database schema...")

    initialize_database()

    print("Database schema initialized.")

    # -----------------------------------------------------
    # 3. Validate database
    # -----------------------------------------------------

    print("\n[3/5] Validating database...")

    check_database()

    print("Database validation successful.")

    # -----------------------------------------------------
    # 4. Seed membership plans
    # -----------------------------------------------------

    print("\n[4/5] Seeding membership plans...")

    inserted_plans = seed_membership_plans()

    print(
        f"Membership plans inserted: {inserted_plans}"
    )

    # -----------------------------------------------------
    # 5. Create initial superadmin
    # -----------------------------------------------------

    print("\n[5/5] Checking initial administrator...")

    admin_result = create_initial_superadmin()

    print(admin_result)

    # -----------------------------------------------------
    # Finish
    # -----------------------------------------------------

    print("\n")
    print("=" * 55)
    print("DATABASE INITIALIZATION COMPLETED")
    print("=" * 55)
    print("\n")


# =========================================================
# EXECUTION
# =========================================================

if __name__ == "__main__":
    run_seed()


# =========================================================
# END OF SEED
# =========================================================