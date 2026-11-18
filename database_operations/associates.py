"""Institution associates: accounts created by an institution, enabled by OPRIA.

An institution manager (owner/admin/manager) registers associates from the
institution dashboard. The account starts as 'pending' and only becomes usable
when an OPRIA administrator approves it (or suspends it later).
"""

import sqlite3

import bcrypt

from config import PASSWORD_HASH_ROUNDS
from database.connection import database_connection
from database_operations.mvp import _require_active_user, _require_admin, new_id
from modules.auth.register import normalize_email, validate_email, validate_password

MANAGER_ROLES = ("owner", "admin", "manager")


def get_associate_context(user_id):
    """Institution of an associate, or None if the user is not an associate."""
    with database_connection() as connection:
        row = connection.execute(
            """
            SELECT o.id, o.name
            FROM institution_associates ia
            JOIN organizations o ON o.id = ia.organization_id
            WHERE ia.user_id = ? AND o.status = 'active'
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def _require_manager(connection, user_id, organization_id):
    _require_active_user(connection, user_id)
    row = connection.execute(
        """
        SELECT om.organization_role
        FROM organization_members om
        JOIN organizations o ON o.id = om.organization_id
        WHERE om.organization_id = ? AND om.user_id = ?
          AND om.status = 'active' AND o.status = 'active'
        """,
        (organization_id, user_id),
    ).fetchone()
    if not row or row["organization_role"] not in MANAGER_ROLES:
        raise PermissionError("Solo la gestiÃ³n de la instituciÃ³n puede administrar asociados.")


def create_associate(creator_id, organization_id, full_name, email, password, confirmation):
    full_name = (full_name or "").strip()
    email = normalize_email(email)
    if not full_name:
        raise ValueError("Indica el nombre completo.")
    if not validate_email(email):
        raise ValueError("Indica un correo electrÃ³nico vÃ¡lido.")
    valid, error = validate_password(password, confirmation)
    if not valid:
        raise ValueError(error)
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=PASSWORD_HASH_ROUNDS)
    ).decode("utf-8")
    user_id = new_id()
    with database_connection() as connection:
        _require_manager(connection, creator_id, organization_id)
        if connection.execute(
            "SELECT 1 FROM users WHERE email = ?", (email,)
        ).fetchone():
            raise ValueError("Ya existe una cuenta con este correo.")
        organization = connection.execute(
            "SELECT name FROM organizations WHERE id = ?", (organization_id,)
        ).fetchone()
        try:
            connection.execute(
                """
                INSERT INTO users (id, email, password_hash, full_name, status)
                VALUES (?, ?, ?, ?, 'pending')
                """,
                (user_id, email, password_hash, full_name),
            )
        except sqlite3.IntegrityError:
            raise ValueError("No se pudo crear el asociado.")
        connection.execute(
            """
            INSERT INTO institution_associates (id, user_id, organization_id, created_by)
            VALUES (?, ?, ?, ?)
            """,
            (new_id(), user_id, organization_id, creator_id),
        )
        for admin in connection.execute(
            """
            SELECT DISTINCT ar.user_id FROM user_admin_roles ar
            JOIN users u ON u.id = ar.user_id AND u.status = 'active'
            """
        ).fetchall():
            connection.execute(
                """
                INSERT INTO notifications
                  (id, user_id, title, message, notification_type,
                   reference_type, reference_id)
                VALUES (?, ?, ?, ?, 'registration', 'user', ?)
                """,
                (
                    new_id(), admin["user_id"], "Nuevo asociado por aprobar",
                    f"{organization['name']} registrÃ³ al asociado {full_name}.",
                    user_id,
                ),
            )
        connection.execute(
            """
            INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
            VALUES (?,?,'associate.created','user',?,?)
            """,
            (new_id(), creator_id, user_id, f"{full_name} <{email}>"),
        )
    return user_id


def list_associates(user_id, organization_id):
    with database_connection() as connection:
        _require_manager(connection, user_id, organization_id)
        return [dict(row) for row in connection.execute(
            """
            SELECT u.id, u.full_name, u.email, u.status, ia.created_at
            FROM institution_associates ia
            JOIN users u ON u.id = ia.user_id
            WHERE ia.organization_id = ?
            ORDER BY ia.created_at DESC
            """,
            (organization_id,),
        ).fetchall()]


def remove_associate(user_id, organization_id, associate_user_id):
    with database_connection() as connection:
        _require_manager(connection, user_id, organization_id)
        if not connection.execute(
            """
            SELECT 1 FROM institution_associates
            WHERE user_id = ? AND organization_id = ?
            """,
            (associate_user_id, organization_id),
        ).fetchone():
            raise ValueError("El asociado ya no existe.")
        connection.execute("DELETE FROM users WHERE id = ?", (associate_user_id,))
        connection.execute(
            """
            INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
            VALUES (?,?,'associate.removed','user',?,'')
            """,
            (new_id(), user_id, associate_user_id),
        )


def list_pending_associates(admin_id):
    """Pending associates with their institution, for the OPRIA access queue."""
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return {
            row["user_id"]: row["name"]
            for row in connection.execute(
                """
                SELECT ia.user_id, o.name
                FROM institution_associates ia
                JOIN organizations o ON o.id = ia.organization_id
                """
            ).fetchall()
        }


OPRIA_USER_IDS = "SELECT user_id FROM user_admin_roles"


def list_associate_opportunities(associate_id):
    context = get_associate_context(associate_id)
    if not context:
        raise PermissionError("Se requiere una cuenta de asociado activa.")
    with database_connection() as connection:
        _require_active_user(connection, associate_id)
        return [dict(row) for row in connection.execute(
            f"""
            SELECT p.*, u.full_name AS owner_name, o.name AS organization_name
            FROM projects p
            LEFT JOIN users u ON u.id = p.owner_user_id
            LEFT JOIN organizations o ON o.id = p.owner_organization_id
            WHERE p.status = 'published' AND p.visibility != 'private' AND (
                p.owner_organization_id = ?
                OR p.owner_user_id IN ({OPRIA_USER_IDS})
            )
            ORDER BY p.published_at DESC, p.created_at DESC
            """,
            (context["id"],),
        ).fetchall()]


def list_associate_challenges(associate_id):
    context = get_associate_context(associate_id)
    if not context:
        raise PermissionError("Se requiere una cuenta de asociado activa.")
    with database_connection() as connection:
        _require_active_user(connection, associate_id)
        return [dict(row) for row in connection.execute(
            f"""
            SELECT c.*, u.full_name AS owner_name, o.name AS organization_name
            FROM challenges c
            LEFT JOIN users u ON u.id = c.owner_user_id
            LEFT JOIN organizations o ON o.id = c.owner_organization_id
            WHERE c.status = 'published' AND c.visibility != 'private' AND (
                c.owner_organization_id = ?
                OR c.owner_user_id IN ({OPRIA_USER_IDS})
            )
            ORDER BY c.published_at DESC, c.created_at DESC
            """,
            (context["id"],),
        ).fetchall()]


def list_associate_resources(associate_id):
    context = get_associate_context(associate_id)
    if not context:
        raise PermissionError("Se requiere una cuenta de asociado activa.")
    with database_connection() as connection:
        _require_active_user(connection, associate_id)
        return [dict(row) for row in connection.execute(
            f"""
            SELECT r.*, o.name AS organization_name
            FROM resources r
            LEFT JOIN organizations o ON o.id = r.owner_organization_id
            WHERE r.status = 'published' AND r.visibility != 'private' AND (
                r.owner_organization_id = ?
                OR r.owner_user_id IN ({OPRIA_USER_IDS})
            )
            ORDER BY r.published_at DESC, r.created_at DESC
            """,
            (context["id"],),
        ).fetchall()]
