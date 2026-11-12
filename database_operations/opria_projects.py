"""Projects requested to OPRIA.

Flow: any active user requests a project -> OPRIA talks to them (WhatsApp,
including the budget) and moves the project through its statuses -> once the
work is in progress it is completed only when BOTH OPRIA and the requester
confirm it.
"""

from database_operations.mvp import (
    _require_active_user,
    _require_admin,
    new_id,
)
from database.connection import database_connection

PROJECT_TYPES = (
    "Consultoría",
    "Desarrollo de producto o software",
    "IA y automatización",
    "Formación",
    "Otro",
)
# "completed" is reached only through the double confirmation.
ADMIN_STATUSES = ("requested", "in_conversation", "proposal_sent", "in_progress", "discarded")


def _notify(connection, user_id, title, message, kind, ref_id):
    connection.execute(
        """
        INSERT INTO notifications
          (id, user_id, title, message, notification_type, reference_type, reference_id)
        VALUES (?, ?, ?, ?, ?, 'opria_project', ?)
        """,
        (new_id(), user_id, title, message, kind, ref_id),
    )


def _notify_admins(connection, title, message, kind, ref_id):
    for admin in connection.execute(
        """
        SELECT DISTINCT ar.user_id FROM user_admin_roles ar
        JOIN users u ON u.id = ar.user_id AND u.status = 'active'
        """
    ).fetchall():
        _notify(connection, admin["user_id"], title, message, kind, ref_id)


def _audit(connection, user_id, action, project_id, details=""):
    connection.execute(
        """
        INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
        VALUES (?,?,?,'opria_project',?,?)
        """,
        (new_id(), user_id, action, project_id, details),
    )


def _get_project(connection, project_id):
    project = connection.execute(
        "SELECT * FROM opria_projects WHERE id=?", (project_id,)
    ).fetchone()
    if not project:
        raise ValueError("El proyecto ya no existe.")
    return project


def submit_opria_project(user_id, values, organization_id=None):
    title = (values.get("title") or "").strip()
    description = (values.get("description") or "").strip()
    project_type = (values.get("project_type") or "").strip()
    if not title or not description:
        raise ValueError("Indica el título y una descripción del proyecto.")
    if project_type not in PROJECT_TYPES:
        raise ValueError("Tipo de proyecto no válido.")
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        if organization_id and not connection.execute(
            """
            SELECT 1 FROM organization_members
            WHERE organization_id=? AND user_id=? AND status='active'
              AND organization_role IN ('owner','admin')
            """,
            (organization_id, user_id),
        ).fetchone():
            raise PermissionError(
                "Solo el owner o un admin de la organización puede solicitar en su nombre."
            )
        requester = connection.execute(
            "SELECT full_name FROM users WHERE id=?", (user_id,)
        ).fetchone()
        project_id = new_id()
        connection.execute(
            """
            INSERT INTO opria_projects (
                id, requester_user_id, organization_id, project_type,
                title, description, timeline
            ) VALUES (?,?,?,?,?,?,?)
            """,
            (
                project_id, user_id, organization_id or None, project_type,
                title, description, (values.get("timeline") or "").strip(),
            ),
        )
        _notify_admins(
            connection, "Nuevo proyecto con OPRIA",
            f"{requester['full_name']} solicita un proyecto: {title}.",
            "opria_project_request", project_id,
        )
        _audit(connection, user_id, "opria_project_requested", project_id, title)
        return project_id


def list_my_opria_projects(user_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        return [
            dict(row) for row in connection.execute(
                """
                SELECT p.*, o.name AS organization_name
                FROM opria_projects p
                LEFT JOIN organizations o ON o.id=p.organization_id
                WHERE p.requester_user_id=?
                ORDER BY p.created_at DESC
                """,
                (user_id,),
            ).fetchall()
        ]


def list_opria_projects_for_admin(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return [
            dict(row) for row in connection.execute(
                """
                SELECT p.*, u.full_name AS requester_name, u.email AS requester_email,
                       u.registration_type AS requester_role,
                       o.name AS organization_name
                FROM opria_projects p
                JOIN users u ON u.id=p.requester_user_id
                LEFT JOIN organizations o ON o.id=p.organization_id
                ORDER BY p.created_at DESC
                """
            ).fetchall()
        ]


def set_opria_project_status(admin_id, project_id, status, admin_notes=None):
    if status not in ADMIN_STATUSES:
        raise ValueError("Estado de proyecto no válido.")
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        project = _get_project(connection, project_id)
        if project["status"] == "completed":
            raise ValueError("El proyecto ya está completado.")
        notes = project["admin_notes"] if admin_notes is None else admin_notes.strip()
        # Leaving "in progress" invalidates any previous completion confirmation.
        connection.execute(
            """
            UPDATE opria_projects
            SET status=?, admin_notes=?, opria_confirmed_by=NULL,
                opria_confirmed_at=NULL, requester_confirmed_at=NULL,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (status, notes, project_id),
        )
        if status != project["status"]:
            _notify(
                connection, project["requester_user_id"], "Tu proyecto con OPRIA avanzó",
                f"«{project['title']}» ahora está: {status}.",
                "opria_project_status", project_id,
            )
        _audit(connection, admin_id, "opria_project_status", project_id, status)


def _finish_if_confirmed(connection, project_id, actor_id):
    project = _get_project(connection, project_id)
    if project["opria_confirmed_at"] and project["requester_confirmed_at"]:
        connection.execute(
            """
            UPDATE opria_projects
            SET status='completed', completed_at=CURRENT_TIMESTAMP,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (project_id,),
        )
        _audit(connection, actor_id, "opria_project_completed", project_id)
        return "completed"
    return "pending"


def confirm_completion_as_opria(admin_id, project_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        project = _get_project(connection, project_id)
        if project["status"] != "in_progress":
            raise ValueError("Solo se puede confirmar un proyecto en curso.")
        connection.execute(
            """
            UPDATE opria_projects
            SET opria_confirmed_by=?, opria_confirmed_at=CURRENT_TIMESTAMP,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (admin_id, project_id),
        )
        if not project["requester_confirmed_at"]:
            _notify(
                connection, project["requester_user_id"], "Confirma el cierre de tu proyecto",
                f"OPRIA confirmó la finalización de «{project['title']}». Falta tu confirmación.",
                "opria_project_confirm", project_id,
            )
        _audit(connection, admin_id, "opria_project_confirmed_by_opria", project_id)
        return _finish_if_confirmed(connection, project_id, admin_id)


def confirm_completion_as_requester(user_id, project_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        project = _get_project(connection, project_id)
        if project["requester_user_id"] != user_id:
            raise PermissionError("Solo quien solicitó el proyecto puede confirmarlo.")
        if project["status"] != "in_progress":
            raise ValueError("Solo se puede confirmar un proyecto en curso.")
        connection.execute(
            """
            UPDATE opria_projects
            SET requester_confirmed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (project_id,),
        )
        if not project["opria_confirmed_at"]:
            _notify_admins(
                connection, "Cierre de proyecto confirmado por el solicitante",
                f"El solicitante confirmó la finalización de «{project['title']}».",
                "opria_project_confirm", project_id,
            )
        _audit(connection, user_id, "opria_project_confirmed_by_requester", project_id)
        return _finish_if_confirmed(connection, project_id, user_id)
