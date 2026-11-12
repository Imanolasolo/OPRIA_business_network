"""Challenges: publish, moderate, propose, shortlist and dual-confirm a winner.

Flow: the challenger publishes -> OPRIA moderates -> eligible partners send
proposals -> OPRIA shortlists and presents them to the challenger -> the
winner is selected only when BOTH OPRIA and the challenger confirm it.
"""

from database_operations.mvp import (
    _active_member,
    _can_hold_publish_grant,
    _require_active_user,
    _require_admin,
    _require_publisher,
    new_id,
)
from database.connection import database_connection

VISIBILITIES = ("public", "partners", "executive", "private")


def _notify(connection, user_id, title, message, kind, ref_id):
    connection.execute(
        """
        INSERT INTO notifications
          (id, user_id, title, message, notification_type, reference_type, reference_id)
        VALUES (?, ?, ?, ?, ?, 'challenge', ?)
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


def _audit(connection, user_id, action, entity_id, details=""):
    connection.execute(
        """
        INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
        VALUES (?,?,?,'challenge',?,?)
        """,
        (new_id(), user_id, action, entity_id, details),
    )


def _allowed_visibilities(plan):
    allowed = ["public"]
    if plan in ("business", "executive"):
        allowed.append("partners")
    if plan == "executive":
        allowed.append("executive")
    return allowed


def _is_owner_side(connection, challenge, user_id):
    """The challenger is the author or an owner/admin of the owning organization."""
    if challenge["owner_user_id"] == user_id:
        return True
    if challenge["owner_organization_id"]:
        return connection.execute(
            """
            SELECT 1 FROM organization_members
            WHERE organization_id=? AND user_id=? AND status='active'
              AND organization_role IN ('owner','admin')
            """,
            (challenge["owner_organization_id"], user_id),
        ).fetchone() is not None
    return False


def _is_org_member(connection, challenge, user_id):
    return bool(challenge["owner_organization_id"]) and connection.execute(
        """
        SELECT 1 FROM organization_members
        WHERE organization_id=? AND user_id=? AND status='active'
        """,
        (challenge["owner_organization_id"], user_id),
    ).fetchone() is not None


def _get_challenge(connection, challenge_id):
    challenge = connection.execute(
        "SELECT * FROM challenges WHERE id=?", (challenge_id,)
    ).fetchone()
    if not challenge:
        raise ValueError("El desafío ya no existe.")
    return challenge


def submit_challenge(user_id, values, organization_id=None):
    title = (values.get("title") or "").strip()
    description = (values.get("description") or "").strip()
    if not title or not description:
        raise ValueError("Indica el título y la descripción del desafío.")
    visibility = values.get("visibility", "private")
    if visibility not in VISIBILITIES:
        raise ValueError("Visibilidad de desafío no válida.")
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        _require_publisher(connection, user_id)
        plan = _active_member(connection, user_id)
        if not plan:
            raise PermissionError("Se requiere una membresía activa para publicar.")
        if visibility == "partners" and plan not in ("business", "executive"):
            raise PermissionError("La visibilidad partners requiere esa membresía.")
        if visibility == "executive" and plan != "executive":
            raise PermissionError("La visibilidad executive requiere esa membresía.")
        owner_org = None
        if organization_id:
            if not connection.execute(
                """
                SELECT 1 FROM organization_members
                WHERE organization_id=? AND user_id=? AND status='active'
                """,
                (organization_id, user_id),
            ).fetchone():
                raise PermissionError("No tienes acceso a esta organización.")
            owner_org = organization_id
        challenge_id = new_id()
        connection.execute(
            """
            INSERT INTO challenges (
                id, title, description, category, required_capabilities,
                deadline, owner_user_id, owner_organization_id, visibility
            ) VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                challenge_id, title, description,
                (values.get("category") or "").strip(),
                (values.get("required_capabilities") or "").strip(),
                (values.get("deadline") or "").strip(),
                user_id, owner_org, visibility,
            ),
        )
        _notify_admins(
            connection, "Nuevo desafío por moderar", title, "challenge_submitted",
            challenge_id,
        )
        return challenge_id


def list_challenges(user_id):
    """Published challenges visible to the user, with their own always included."""
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        allowed = _allowed_visibilities(_active_member(connection, user_id))
        placeholders = ",".join("?" for _ in allowed)
        rows = connection.execute(
            f"""
            SELECT c.*, u.full_name AS owner_name, o.name AS organization_name
            FROM challenges c
            LEFT JOIN users u ON u.id=c.owner_user_id
            LEFT JOIN organizations o ON o.id=c.owner_organization_id
            WHERE c.status='published' AND (
                c.visibility IN ({placeholders})
                OR c.owner_user_id=?
                OR EXISTS (SELECT 1 FROM organization_members om
                    WHERE om.organization_id=c.owner_organization_id
                      AND om.user_id=? AND om.status='active')
            )
            ORDER BY c.published_at DESC, c.created_at DESC
            """,
            (*allowed, user_id, user_id),
        ).fetchall()
        return [dict(row) for row in rows]


def list_my_challenges(user_id):
    """Challenges owned by the user or their organization, in any status."""
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        rows = connection.execute(
            """
            SELECT c.*,
                   (SELECT COUNT(*) FROM challenge_proposals p
                    WHERE p.challenge_id=c.id) AS proposal_count
            FROM challenges c
            WHERE c.owner_user_id=?
               OR EXISTS (SELECT 1 FROM organization_members om
                    WHERE om.organization_id=c.owner_organization_id
                      AND om.user_id=? AND om.status='active')
            ORDER BY c.created_at DESC
            """,
            (user_id, user_id),
        ).fetchall()
        return [dict(row) for row in rows]


def submit_proposal(user_id, challenge_id, summary, details=""):
    summary = (summary or "").strip()
    if not summary:
        raise ValueError("Describe tu propuesta.")
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        if not _can_hold_publish_grant(connection, user_id):
            raise PermissionError("Tu tipo de cuenta solo permite consultar contenido.")
        challenge = _get_challenge(connection, challenge_id)
        if challenge["status"] != "published":
            raise ValueError("Este desafío ya no recibe propuestas.")
        allowed = _allowed_visibilities(_active_member(connection, user_id))
        is_own = challenge["owner_user_id"] == user_id or _is_org_member(
            connection, challenge, user_id
        )
        if is_own:
            raise PermissionError("No puedes proponer soluciones a tu propio desafío.")
        if challenge["visibility"] not in allowed:
            raise PermissionError("Tu membresía no da acceso a este desafío.")
        if connection.execute(
            "SELECT 1 FROM challenge_proposals WHERE challenge_id=? AND proposer_user_id=?",
            (challenge_id, user_id),
        ).fetchone():
            raise ValueError("Ya enviaste una propuesta a este desafío.")
        proposal_id = new_id()
        connection.execute(
            """
            INSERT INTO challenge_proposals (id,challenge_id,proposer_user_id,summary,details)
            VALUES (?,?,?,?,?)
            """,
            (proposal_id, challenge_id, user_id, summary, (details or "").strip()),
        )
        _notify_admins(
            connection, "Nueva propuesta a un desafío",
            f"Desafío: {challenge['title']}", "challenge_proposal", challenge_id,
        )
        return proposal_id


def list_my_proposals(user_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        return [dict(r) for r in connection.execute(
            """
            SELECT p.id,p.summary,p.status,p.created_at,
                   c.title AS challenge_title, c.status AS challenge_status
            FROM challenge_proposals p JOIN challenges c ON c.id=p.challenge_id
            WHERE p.proposer_user_id=? ORDER BY p.created_at DESC
            """,
            (user_id,),
        ).fetchall()]


# ---------------------------------------------------------------- admin side

def list_challenge_overview(admin_id):
    """Published challenges with their proposals, for OPRIA to shortlist."""
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        challenges = [dict(r) for r in connection.execute(
            """
            SELECT c.*, u.full_name AS owner_name, o.name AS organization_name
            FROM challenges c
            LEFT JOIN users u ON u.id=c.owner_user_id
            LEFT JOIN organizations o ON o.id=c.owner_organization_id
            WHERE c.status IN ('published','closed')
            ORDER BY c.created_at DESC
            """
        ).fetchall()]
        for challenge in challenges:
            challenge["proposals"] = [dict(r) for r in connection.execute(
                """
                SELECT p.*, u.full_name AS proposer_name, u.email AS proposer_email
                FROM challenge_proposals p JOIN users u ON u.id=p.proposer_user_id
                WHERE p.challenge_id=? ORDER BY p.created_at
                """,
                (challenge["id"],),
            ).fetchall()]
        return challenges


def shortlist_proposal(admin_id, proposal_id, shortlisted=True):
    """OPRIA shortlists a proposal and thereby presents it to the challenger."""
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        proposal = connection.execute(
            "SELECT * FROM challenge_proposals WHERE id=?", (proposal_id,)
        ).fetchone()
        if not proposal:
            raise ValueError("La propuesta ya no existe.")
        challenge = _get_challenge(connection, proposal["challenge_id"])
        if challenge["status"] != "published":
            raise ValueError("El desafío ya está cerrado.")
        if proposal["status"] not in ("submitted", "shortlisted"):
            raise ValueError("La propuesta ya no admite cambios.")
        if shortlisted:
            connection.execute(
                """
                UPDATE challenge_proposals
                SET status='shortlisted', shortlisted_by=?, shortlisted_at=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (admin_id, proposal_id),
            )
            if challenge["owner_user_id"]:
                _notify(
                    connection, challenge["owner_user_id"],
                    "OPRIA te presenta una propuesta",
                    f"Hay una propuesta preseleccionada para «{challenge['title']}».",
                    "challenge_shortlist", challenge["id"],
                )
        else:
            connection.execute(
                """
                UPDATE challenge_proposals
                SET status='submitted', shortlisted_by=NULL, shortlisted_at=NULL,
                    opria_confirmed_by=NULL, opria_confirmed_at=NULL,
                    challenger_confirmed_by=NULL, challenger_confirmed_at=NULL
                WHERE id=?
                """,
                (proposal_id,),
            )
        _audit(
            connection, admin_id,
            "challenge.proposal_shortlisted" if shortlisted else "challenge.proposal_unlisted",
            challenge["id"], proposal_id,
        )


def close_challenge(admin_id, challenge_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        challenge = _get_challenge(connection, challenge_id)
        if challenge["status"] != "published":
            raise ValueError("Solo se pueden cerrar desafíos publicados.")
        connection.execute(
            """
            UPDATE challenges SET status='closed', closed_at=CURRENT_TIMESTAMP,
                updated_at=CURRENT_TIMESTAMP WHERE id=?
            """,
            (challenge_id,),
        )
        connection.execute(
            """
            UPDATE challenge_proposals SET status='discarded'
            WHERE challenge_id=? AND status IN ('submitted','shortlisted')
            """,
            (challenge_id,),
        )
        _audit(connection, admin_id, "challenge.closed", challenge_id)


# ----------------------------------------------------- challenger's presented

def list_presented_proposals(user_id):
    """Proposals OPRIA presented (shortlisted) for the challenges the user owns."""
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        rows = connection.execute(
            """
            SELECT p.id,p.summary,p.details,p.status,
                   p.opria_confirmed_at,p.challenger_confirmed_at,
                   c.id AS challenge_id, c.title AS challenge_title,
                   c.owner_user_id, c.owner_organization_id,
                   u.full_name AS proposer_name
            FROM challenge_proposals p
            JOIN challenges c ON c.id=p.challenge_id
            JOIN users u ON u.id=p.proposer_user_id
            WHERE p.status IN ('shortlisted','selected')
            ORDER BY p.shortlisted_at DESC
            """
        ).fetchall()
        return [
            dict(row) for row in rows
            if _is_owner_side(connection, row, user_id)
        ]


# ------------------------------------------------------ double confirmation

def _confirm(connection, actor_id, proposal_id, side):
    proposal = connection.execute(
        "SELECT * FROM challenge_proposals WHERE id=?", (proposal_id,)
    ).fetchone()
    if not proposal:
        raise ValueError("La propuesta ya no existe.")
    challenge = _get_challenge(connection, proposal["challenge_id"])
    if challenge["status"] != "published":
        raise ValueError("El desafío ya está cerrado.")
    if proposal["status"] != "shortlisted":
        raise ValueError("Solo se pueden confirmar propuestas preseleccionadas por OPRIA.")
    column = "opria" if side == "opria" else "challenger"
    connection.execute(
        f"""
        UPDATE challenge_proposals
        SET {column}_confirmed_by=?, {column}_confirmed_at=CURRENT_TIMESTAMP
        WHERE id=?
        """,
        (actor_id, proposal_id),
    )
    _audit(connection, actor_id, f"challenge.{column}_confirmed", challenge["id"], proposal_id)
    done = connection.execute(
        """
        SELECT 1 FROM challenge_proposals
        WHERE id=? AND opria_confirmed_at IS NOT NULL
          AND challenger_confirmed_at IS NOT NULL
        """,
        (proposal_id,),
    ).fetchone()
    if not done:
        return "pending"
    connection.execute(
        "UPDATE challenge_proposals SET status='selected' WHERE id=?", (proposal_id,)
    )
    connection.execute(
        """
        UPDATE challenge_proposals SET status='discarded'
        WHERE challenge_id=? AND id<>? AND status IN ('submitted','shortlisted')
        """,
        (challenge["id"], proposal_id),
    )
    connection.execute(
        """
        UPDATE challenges SET status='closed', selected_proposal_id=?,
            closed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=?
        """,
        (proposal_id, challenge["id"]),
    )
    _notify(
        connection, proposal["proposer_user_id"], "Tu propuesta fue seleccionada",
        f"Ganaste el desafío «{challenge['title']}». OPRIA te contactará.",
        "challenge_selected", challenge["id"],
    )
    if challenge["owner_user_id"]:
        _notify(
            connection, challenge["owner_user_id"], "Desafío resuelto",
            f"Se seleccionó la propuesta ganadora de «{challenge['title']}».",
            "challenge_selected", challenge["id"],
        )
    _audit(connection, actor_id, "challenge.selected", challenge["id"], proposal_id)
    return "selected"


def confirm_selection_as_opria(admin_id, proposal_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return _confirm(connection, admin_id, proposal_id, "opria")


def confirm_selection_as_challenger(user_id, proposal_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        proposal = connection.execute(
            "SELECT challenge_id FROM challenge_proposals WHERE id=?", (proposal_id,)
        ).fetchone()
        if not proposal:
            raise ValueError("La propuesta ya no existe.")
        challenge = _get_challenge(connection, proposal["challenge_id"])
        if not _is_owner_side(connection, challenge, user_id):
            raise PermissionError("Solo el retador puede confirmar la selección.")
        return _confirm(connection, user_id, proposal_id, "challenger")
