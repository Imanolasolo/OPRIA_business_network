"""Admin notifications and WhatsApp click-to-chat links for new registrations."""

import uuid
from urllib.parse import quote

from config import WHATSAPP_NUMBER
from database.connection import database_connection

REGISTRATION_ROLE_LABELS = {
    "individual": "Individual Member",
    "business": "Business Partner",
    "organization": "Organization",
}


def build_whatsapp_url(role_label):
    message = f"Quiero entrar al business network de OPRIA como {role_label}"
    return f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"


def notify_admins_of_registration(connection, user_id, full_name, registration_type):
    role_label = REGISTRATION_ROLE_LABELS.get(registration_type, registration_type)
    admins = connection.execute(
        """
        SELECT DISTINCT ar.user_id
        FROM user_admin_roles ar
        JOIN users u ON u.id = ar.user_id AND u.status = 'active'
        """
    ).fetchall()
    for admin in admins:
        connection.execute(
            """
            INSERT INTO notifications
              (id, user_id, title, message, notification_type,
               reference_type, reference_id)
            VALUES (?, ?, ?, ?, 'registration', 'user', ?)
            """,
            (
                str(uuid.uuid4()),
                admin["user_id"],
                "Nueva solicitud de acceso",
                f"{full_name} quiere entrar al business network de OPRIA como {role_label}.",
                user_id,
            ),
        )


PUBLISH_REQUEST = "publish_request"
PAID_REQUEST = "paid_content_request"


def build_request_whatsapp_url(kind, role_label):
    if kind == PUBLISH_REQUEST:
        message = f"Quiero solicitar permiso para publicar contenido en el business network de OPRIA como {role_label}"
    else:
        message = f"Quiero acceder a contenido de pago en el business network de OPRIA como {role_label}"
    return f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"


def build_challenge_proposal_whatsapp_url(challenge_title, summary, proposer_name):
    summary = " ".join((summary or "").split())
    if len(summary) > 400:
        summary = summary[:397] + "..."
    message = (
        f"Hola OPRIA, soy {proposer_name}. Quiero presentar mi propuesta para el "
        f"desafío «{challenge_title}»: {summary}"
    )
    return f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"


def build_join_whatsapp_url(item_label, item_title, person_name):
    message = (
        f"Hola OPRIA, soy {person_name}. Quiero unirme a {item_label} "
        f"«{item_title}». ¿Me confirman mi aceptación?"
    )
    return f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"


def build_opria_project_whatsapp_url(project_type, title, summary, person_name):
    summary = " ".join((summary or "").split())
    if len(summary) > 400:
        summary = summary[:397] + "..."
    message = (
        f"Hola OPRIA, soy {person_name}. Quiero definir un proyecto con ustedes "
        f"({project_type}): «{title}». {summary} Me gustaría hablar de alcance y presupuesto."
    )
    return f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"


def request_access(user_id, kind):
    """Notify admins of a publish / paid-content request (deduped while unread)."""
    if kind not in (PUBLISH_REQUEST, PAID_REQUEST):
        raise ValueError("Tipo de solicitud no válido.")
    with database_connection() as connection:
        user = connection.execute(
            "SELECT full_name, registration_type FROM users WHERE id=? AND status='active'",
            (user_id,),
        ).fetchone()
        if not user:
            raise PermissionError("Se requiere una cuenta activa.")
        role = REGISTRATION_ROLE_LABELS.get(user["registration_type"], "miembro")
        text = ("solicita permiso para publicar contenido"
                if kind == PUBLISH_REQUEST else "solicita acceso a contenido de pago")
        admins = connection.execute(
            """
            SELECT DISTINCT ar.user_id FROM user_admin_roles ar
            JOIN users u ON u.id = ar.user_id AND u.status = 'active'
            """
        ).fetchall()
        for admin in admins:
            exists = connection.execute(
                """
                SELECT 1 FROM notifications
                WHERE user_id=? AND notification_type=? AND reference_id=? AND is_read=0
                """,
                (admin["user_id"], kind, user_id),
            ).fetchone()
            if exists:
                continue
            connection.execute(
                """
                INSERT INTO notifications
                  (id, user_id, title, message, notification_type,
                   reference_type, reference_id)
                VALUES (?, ?, ?, ?, ?, 'user', ?)
                """,
                (str(uuid.uuid4()), admin["user_id"], "Nueva solicitud",
                 f"{user['full_name']} ({role}) {text}.", kind, user_id),
            )


def list_unread_notifications(admin_id):
    with database_connection() as connection:
        return [dict(row) for row in connection.execute(
            """
            SELECT id, title, message, created_at
            FROM notifications
            WHERE user_id = ? AND is_read = 0
            ORDER BY created_at DESC
            """,
            (admin_id,),
        ).fetchall()]


def mark_notification_read(admin_id, notification_id):
    with database_connection() as connection:
        connection.execute(
            """
            UPDATE notifications
            SET is_read = 1, read_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (notification_id, admin_id),
        )
