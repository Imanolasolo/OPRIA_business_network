"""MVP business operations with authorization enforced at the data boundary."""

import sqlite3
import uuid

from database.connection import database_connection


def new_id():
    return str(uuid.uuid4())


def _active_member(connection, user_id):
    row = connection.execute(
        """
        SELECT plan_code FROM (
            SELECT mp.code AS plan_code
            FROM user_memberships um
            JOIN membership_plans mp ON mp.id = um.plan_id
            WHERE um.user_id = ? AND um.status = 'active'
              AND (um.starts_at IS NULL OR datetime(um.starts_at) <= CURRENT_TIMESTAMP)
              AND (um.expires_at IS NULL OR datetime(um.expires_at) > CURRENT_TIMESTAMP)
            UNION ALL
            SELECT mp.code AS plan_code
            FROM organization_members org_member
            JOIN organizations org ON org.id = org_member.organization_id
            JOIN organization_memberships org_plan
              ON org_plan.organization_id = org.id
            JOIN membership_plans mp ON mp.id = org_plan.plan_id
            WHERE org_member.user_id = ? AND org_member.status = 'active'
              AND org.status = 'active' AND org_plan.status = 'active'
              AND (org_plan.starts_at IS NULL OR datetime(org_plan.starts_at) <= CURRENT_TIMESTAMP)
              AND (org_plan.expires_at IS NULL OR datetime(org_plan.expires_at) > CURRENT_TIMESTAMP)
        )
        ORDER BY CASE plan_code
            WHEN 'executive' THEN 3 WHEN 'business' THEN 2 ELSE 1 END DESC
        LIMIT 1
        """,
        (user_id, user_id),
    ).fetchone()
    return row["plan_code"] if row else None


def _is_admin(connection, user_id):
    return connection.execute(
        "SELECT 1 FROM user_admin_roles WHERE user_id = ? LIMIT 1",
        (user_id,),
    ).fetchone() is not None


def _require_admin(connection, user_id):
    if not user_id or not _is_admin(connection, user_id):
        raise PermissionError("Se requiere un rol administrativo OPRIA.")
    _require_active_user(connection, user_id)


def _require_active_user(connection, user_id):
    user = connection.execute(
        "SELECT 1 FROM users WHERE id=? AND status='active'",
        (user_id,),
    ).fetchone()
    if not user:
        raise PermissionError("Se requiere una cuenta activa.")


def _can_hold_publish_grant(connection, user_id):
    """Only Business Partner / Organization accounts may publish."""
    row = connection.execute(
        """
        SELECT registration_type,
               EXISTS (SELECT 1 FROM organization_members om
                       WHERE om.user_id=users.id AND om.status='active') AS in_org
        FROM users WHERE id=?
        """,
        (user_id,),
    ).fetchone()
    return bool(row) and (
        row["registration_type"] in ("business", "organization") or bool(row["in_org"])
    )


def _has_publish_grant(connection, user_id):
    return connection.execute(
        "SELECT 1 FROM user_grants WHERE user_id=? AND grant_type='publish'",
        (user_id,),
    ).fetchone() is not None


def _require_publisher(connection, user_id):
    if not _can_hold_publish_grant(connection, user_id):
        raise PermissionError("Tu tipo de cuenta solo permite consultar contenido.")
    if not _has_publish_grant(connection, user_id):
        raise PermissionError(
            "Necesitas el permiso de OPRIA para publicar. "
            "Solicítalo por WhatsApp desde tu panel."
        )


def get_publishing_status(user_id):
    with database_connection() as connection:
        eligible = _can_hold_publish_grant(connection, user_id)
        return {
            "eligible": eligible,
            "granted": eligible and _has_publish_grant(connection, user_id),
            "plan": _active_member(connection, user_id),
        }


def set_publish_permission(user_id, allow, admin_id=None):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        user = connection.execute(
            "SELECT full_name,email FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not user:
            raise ValueError("La cuenta ya no existe.")
        if allow:
            if not _can_hold_publish_grant(connection, user_id):
                raise ValueError(
                    "Solo las cuentas Business Partner u Organization "
                    "pueden recibir permiso de publicación."
                )
            connection.execute(
                """
                INSERT OR IGNORE INTO user_grants (id,user_id,grant_type,granted_by)
                VALUES (?,?,'publish',?)
                """,
                (new_id(), user_id, admin_id),
            )
        else:
            connection.execute(
                "DELETE FROM user_grants WHERE user_id=? AND grant_type='publish'",
                (user_id,),
            )
        connection.execute(
            """
            INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
            VALUES (?,?,?,'user',?,?)
            """,
            (
                new_id(), admin_id,
                "publish.granted" if allow else "publish.revoked",
                user_id, f"{user['full_name']} <{user['email']}>",
            ),
        )


def set_user_plan(user_id, plan_code, admin_id=None):
    """Change the membership plan, which controls access to paid content."""
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        _require_active_user(connection, user_id)
        plan = connection.execute(
            "SELECT id FROM membership_plans WHERE code=? AND is_active=1",
            (plan_code,),
        ).fetchone()
        if not plan:
            raise ValueError("Plan de membresía no válido.")
        membership = connection.execute(
            """
            SELECT id FROM user_memberships WHERE user_id=?
            ORDER BY created_at DESC LIMIT 1
            """,
            (user_id,),
        ).fetchone()
        if membership:
            connection.execute(
                """
                UPDATE user_memberships
                SET plan_id=?, status='active', approved_by=?,
                    approved_at=CURRENT_TIMESTAMP,
                    starts_at=COALESCE(starts_at,CURRENT_TIMESTAMP),
                    expires_at=NULL, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (plan["id"], admin_id, membership["id"]),
            )
        else:
            connection.execute(
                """
                INSERT INTO user_memberships
                  (id,user_id,plan_id,status,approved_by,approved_at,starts_at)
                VALUES (?,?,?,'active',?,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)
                """,
                (new_id(), user_id, plan["id"], admin_id),
            )
        connection.execute(
            """
            INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
            VALUES (?,?,'membership.plan_changed','user',?,?)
            """,
            (new_id(), admin_id, user_id, f"plan: {plan_code}"),
        )


def get_dashboard_counts(user_id):
    with database_connection() as connection:
        return {
            "members": connection.execute(
                "SELECT COUNT(*) FROM users WHERE status='active'"
            ).fetchone()[0],
            "organizations": connection.execute(
                "SELECT COUNT(*) FROM organizations WHERE status='active'"
            ).fetchone()[0],
            "opportunities": connection.execute(
                "SELECT COUNT(*) FROM projects WHERE status='published'"
            ).fetchone()[0],
            "events": connection.execute(
                "SELECT COUNT(*) FROM events WHERE status='published'"
            ).fetchone()[0],
            "membership": _active_member(connection, user_id),
        }


def update_profile(user_id, values):
    allowed = {
        "job_title", "biography", "country", "city", "sectors",
        "specialties", "capabilities", "interests", "website",
        "linkedin_url",
    }
    clean = {key: (value or "").strip() for key, value in values.items() if key in allowed}
    if not clean:
        return
    clean["directory_visible"] = int(bool(values.get("directory_visible", False)))
    clean["contact_visible"] = int(bool(values.get("contact_visible", False)))
    fields = list(clean)
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        connection.execute(
            "INSERT OR IGNORE INTO user_profiles (id, user_id) VALUES (?, ?)",
            (new_id(), user_id),
        )
        connection.execute(
            "UPDATE user_profiles SET "
            + ", ".join(f"{field} = ?" for field in fields)
            + ", updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
            tuple(clean[field] for field in fields) + (user_id,),
        )


def get_profile(user_id):
    with database_connection() as connection:
        row = connection.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else {}


def list_directory(current_user_id, search=""):
    term = f"%{(search or '').strip()}%"
    with database_connection() as connection:
        _require_active_user(connection, current_user_id)
        rows = connection.execute(
            """
            SELECT u.id, u.full_name, p.job_title, p.biography, p.country,
                   p.city, p.sectors, p.specialties,
                   CASE WHEN p.contact_visible=1 AND EXISTS (
                       SELECT 1 FROM connection_requests cr
                       WHERE cr.status='accepted'
                         AND ((cr.requester_id=u.id AND cr.recipient_id=?)
                           OR (cr.requester_id=? AND cr.recipient_id=u.id))
                   ) THEN u.email ELSE NULL END AS contact_email,
                   CASE WHEN p.contact_visible=1 AND EXISTS (
                       SELECT 1 FROM connection_requests cr
                       WHERE cr.status='accepted'
                         AND ((cr.requester_id=u.id AND cr.recipient_id=?)
                           OR (cr.requester_id=? AND cr.recipient_id=u.id))
                   ) THEN p.website ELSE NULL END AS website,
                   CASE WHEN p.contact_visible=1 AND EXISTS (
                       SELECT 1 FROM connection_requests cr
                       WHERE cr.status='accepted'
                         AND ((cr.requester_id=u.id AND cr.recipient_id=?)
                           OR (cr.requester_id=? AND cr.recipient_id=u.id))
                   ) THEN p.linkedin_url ELSE NULL END AS linkedin_url,
                   CASE WHEN EXISTS (
                       SELECT 1 FROM connection_requests cr
                       WHERE cr.status='accepted'
                         AND ((cr.requester_id=u.id AND cr.recipient_id=?)
                           OR (cr.requester_id=? AND cr.recipient_id=u.id))
                   ) THEN 1 ELSE 0 END AS connected
            FROM users u
            JOIN user_profiles p ON p.user_id=u.id
            WHERE u.id != ? AND u.status='active'
              AND p.directory_visible=1
              AND (u.full_name LIKE ? OR COALESCE(p.job_title,'') LIKE ?
                   OR COALESCE(p.country,'') LIKE ? OR COALESCE(p.city,'') LIKE ?
                   OR COALESCE(p.sectors,'') LIKE ?)
            ORDER BY u.full_name
            """,
            (current_user_id, current_user_id, current_user_id, current_user_id,
             current_user_id, current_user_id, current_user_id, current_user_id,
             current_user_id,
             term, term, term, term, term),
        ).fetchall()
        return [dict(row) for row in rows]


def create_connection_request(requester_id, recipient_id, message=""):
    if requester_id == recipient_id:
        raise ValueError("No puedes enviarte una solicitud a ti mismo.")
    with database_connection() as connection:
        _require_active_user(connection, requester_id)
        if not _active_member(connection, requester_id):
            raise PermissionError("Se requiere una membresía activa.")
        recipient = connection.execute(
            "SELECT id FROM users WHERE id=? AND status='active'",
            (recipient_id,),
        ).fetchone()
        if not recipient:
            raise ValueError("El perfil ya no está disponible.")
        existing = connection.execute(
            """
            SELECT status FROM connection_requests
            WHERE (requester_id=? AND recipient_id=?)
               OR (requester_id=? AND recipient_id=?)
            ORDER BY created_at DESC LIMIT 1
            """,
            (requester_id, recipient_id, recipient_id, requester_id),
        ).fetchone()
        if existing and existing["status"] in ("pending", "accepted"):
            raise ValueError("Ya existe una solicitud o conexión.")
        connection.execute(
            """
            INSERT INTO connection_requests (id, requester_id, recipient_id, message)
            VALUES (?, ?, ?, ?)
            """,
            (new_id(), requester_id, recipient_id, (message or "").strip()[:1000]),
        )


def list_connection_requests(user_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        rows = connection.execute(
            """
            SELECT cr.id, cr.requester_id, cr.recipient_id, cr.status,
                   cr.message, cr.created_at, u.full_name,
                   p.job_title, p.country, p.city,
                   CASE WHEN cr.recipient_id=? THEN 'incoming' ELSE 'outgoing' END AS direction
            FROM connection_requests cr
            JOIN users u ON u.id = CASE
                WHEN cr.recipient_id=? THEN cr.requester_id ELSE cr.recipient_id END
            LEFT JOIN user_profiles p ON p.user_id=u.id
            WHERE cr.requester_id=? OR cr.recipient_id=?
            ORDER BY cr.created_at DESC
            """,
            (user_id, user_id, user_id, user_id),
        ).fetchall()
        return [dict(row) for row in rows]


def respond_connection(user_id, request_id, accept):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        connection.execute(
            """
            UPDATE connection_requests SET status=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=? AND recipient_id=? AND status='pending'
            """,
            ("accepted" if accept else "rejected", request_id, user_id),
        )


def list_opportunities(user_id, include_mine=True):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        plan = _active_member(connection, user_id)
        allowed = ["public"]
        if plan in ("business", "executive"):
            allowed.append("partners")
        if plan == "executive":
            allowed.append("executive")
        placeholders = ",".join("?" for _ in allowed)
        query = f"""
            SELECT p.*, u.full_name AS owner_name, o.name AS organization_name
            FROM projects p
            LEFT JOIN users u ON u.id=p.owner_user_id
            LEFT JOIN organizations o ON o.id=p.owner_organization_id
            WHERE p.status='published' AND (
                p.visibility IN ({placeholders})
                OR p.owner_user_id=?
                OR EXISTS (SELECT 1 FROM organization_members om
                    WHERE om.organization_id=p.owner_organization_id
                      AND om.user_id=? AND om.status='active')
            )
            ORDER BY p.published_at DESC, p.created_at DESC
        """
        rows = connection.execute(query, (*allowed, user_id, user_id)).fetchall()
        return [dict(row) for row in rows]


def submit_opportunity(user_id, values, organization_id=None):
    title = (values.get("title") or "").strip()
    description = (values.get("description") or "").strip()
    if not title or not description:
        raise ValueError("Indica el título y la descripción.")
    visibility = values.get("visibility", "private")
    if visibility not in ("public", "partners", "executive", "private"):
        raise ValueError("Visibilidad de oportunidad no válida.")
    project_type = values.get("project_type", "collaboration_opportunity")
    if project_type not in (
        "project_proposal", "business_need", "collaboration_opportunity"
    ):
        raise ValueError("Tipo de oportunidad no válido.")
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
            member = connection.execute(
                """
                SELECT 1 FROM organization_members
                WHERE organization_id=? AND user_id=? AND status='active'
                """,
                (organization_id, user_id),
            ).fetchone()
            if not member:
                raise PermissionError("No tienes acceso a esta organización.")
            owner_org = organization_id
        connection.execute(
            """
            INSERT INTO projects (
                id, title, description, project_type, owner_user_id,
                owner_organization_id, category, objective,
                required_capabilities, country, city, visibility, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_approval')
            """,
            (
                new_id(), title, description,
                project_type,
                None if owner_org else user_id, owner_org,
                (values.get("category") or "").strip(),
                (values.get("objective") or "").strip(),
                (values.get("required_capabilities") or "").strip(),
                (values.get("country") or "").strip(),
                (values.get("city") or "").strip(),
                visibility,
            ),
        )


def list_events(user_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        plan = _active_member(connection, user_id)
        allowed = ["public"]
        if plan:
            allowed.append("members")
        if plan in ("business", "executive"):
            allowed.append("partners")
        if plan == "executive":
            allowed.append("executive")
        placeholders = ",".join("?" for _ in allowed)
        rows = connection.execute(
            f"""
            SELECT e.*, u.full_name AS organizer_name, o.name AS organization_name
            FROM events e
            LEFT JOIN users u ON u.id=e.organizer_user_id
            LEFT JOIN organizations o ON o.id=e.organizer_organization_id
            WHERE e.status='published' AND (
                e.visibility IN ({placeholders}) OR e.organizer_user_id=?
                OR EXISTS (SELECT 1 FROM organization_members om
                    WHERE om.organization_id=e.organizer_organization_id
                    AND om.user_id=? AND om.status='active')
            )
            ORDER BY e.starts_at
            """,
            (*allowed, user_id, user_id),
        ).fetchall()
        return [dict(row) for row in rows]


def list_events_for_admin(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        events = [
            dict(row)
            for row in connection.execute(
                """
                SELECT e.*, u.full_name AS organizer_name, o.name AS organization_name
                FROM events e
                LEFT JOIN users u ON u.id=e.organizer_user_id
                LEFT JOIN organizations o ON o.id=e.organizer_organization_id
                WHERE e.status='published'
                ORDER BY e.starts_at
                """
            ).fetchall()
        ]
        for event in events:
            event["registrations"] = [
                dict(row)
                for row in connection.execute(
                    """
                    SELECT r.status, r.payment_status, r.registered_at, u.full_name, u.email
                    FROM event_registrations r
                    JOIN users u ON u.id=r.user_id
                    WHERE r.event_id=?
                    ORDER BY r.registered_at
                    """,
                    (event["id"],),
                ).fetchall()
            ]
        return events


def register_for_event(user_id, event_id):
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        event = connection.execute(
            "SELECT capacity,visibility FROM events WHERE id=? AND status='published'",
            (event_id,),
        ).fetchone()
        if not event:
            raise ValueError("El evento ya no está disponible.")
        plan = _active_member(connection, user_id)
        allowed = {"public"}
        if plan:
            allowed.add("members")
        if plan in ("business", "executive"):
            allowed.add("partners")
        if plan == "executive":
            allowed.add("executive")
        if event["visibility"] not in allowed:
            raise PermissionError("Tu membresía no permite acceder a este evento.")
        count = connection.execute(
            "SELECT COUNT(*) FROM event_registrations WHERE event_id=? AND status IN ('registered','attended')",
            (event_id,),
        ).fetchone()[0]
        status = "waitlisted" if event["capacity"] and count >= event["capacity"] else "registered"
        connection.execute(
            """
            INSERT INTO event_registrations (id, event_id, user_id, status)
            VALUES (?, ?, ?, ?)
            """,
            (new_id(), event_id, user_id, status),
        )
        return status


def submit_event(user_id, values, organization_id=None):
    title = (values.get("title") or "").strip()
    starts_at = (values.get("starts_at") or "").strip()
    if not title or not starts_at:
        raise ValueError("Indica el nombre y la fecha/hora de inicio.")
    visibility = values.get("visibility", "public")
    if visibility not in ("public", "members", "partners", "executive", "private"):
        raise ValueError("Visibilidad de evento no válida.")
    description = (values.get("description") or "").strip()
    with database_connection() as connection:
        _require_active_user(connection, user_id)
        _require_publisher(connection, user_id)
        plan = _active_member(connection, user_id)
        if not plan:
            raise PermissionError("Se requiere una membresía activa para proponer eventos.")
        if visibility == "partners" and plan not in ("business", "executive"):
            raise PermissionError("La visibilidad partners requiere esa membresía.")
        if visibility == "executive" and plan != "executive":
            raise PermissionError("La visibilidad executive requiere esa membresía.")
        if organization_id:
            member = connection.execute(
                "SELECT 1 FROM organization_members WHERE organization_id=? AND user_id=? AND status='active'",
                (organization_id, user_id),
            ).fetchone()
            if not member:
                raise PermissionError("No tienes acceso a esta organización.")
        connection.execute(
            """
            INSERT INTO events (
                id,title,description,event_type,organizer_user_id,
                organizer_organization_id,location,starts_at,ends_at,
                access_type,visibility,status
            ) VALUES (?,?,?,?,?,?,?,?,?,'free',?,'pending_approval')
            """,
            (
                new_id(), title, description,
                values.get("event_type", "networking"),
                None if organization_id else user_id, organization_id,
                (values.get("location") or "").strip(), starts_at,
                (values.get("ends_at") or "").strip() or None,
                visibility,
            ),
        )


def list_pending_users(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return [dict(r) for r in connection.execute(
            """
            SELECT u.id,u.full_name,u.email,u.status,u.created_at,
                   mr.id AS request_id,mr.requested_plan
            FROM users u LEFT JOIN membership_requests mr
              ON mr.user_id=u.id AND mr.status='pending'
            WHERE u.status='pending'
            ORDER BY u.created_at
            """
        ).fetchall()]


def approve_user(admin_id, user_id, approve=True):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        user = connection.execute(
            "SELECT id FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not user:
            raise ValueError("La cuenta ya no existe.")
        status = "active" if approve else "rejected"
        connection.execute(
            "UPDATE users SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='pending'",
            (status, user_id),
        )
        connection.execute(
            """
            UPDATE user_memberships SET status=?, approved_by=?, approved_at=CURRENT_TIMESTAMP,
                starts_at=CASE WHEN ?='active' THEN COALESCE(starts_at,CURRENT_TIMESTAMP) ELSE starts_at END,
                updated_at=CURRENT_TIMESTAMP
            WHERE user_id=? AND status='pending'
            """,
            (status, admin_id, status, user_id),
        )
        connection.execute(
            """
            UPDATE membership_requests SET status=?, reviewed_by=?, reviewed_at=CURRENT_TIMESTAMP
            WHERE user_id=? AND status='pending'
            """,
            ("approved" if approve else "rejected", admin_id, user_id),
        )
        connection.execute(
            """
            UPDATE organization_members SET status=?
            WHERE user_id=? AND status='pending'
            """,
            (status, user_id),
        )
        connection.execute(
            """
            UPDATE organization_memberships SET status=?, approved_by=?,
                approved_at=CURRENT_TIMESTAMP,
                starts_at=CASE WHEN ?='active' THEN COALESCE(starts_at,CURRENT_TIMESTAMP) ELSE starts_at END,
                updated_at=CURRENT_TIMESTAMP
            WHERE organization_id IN (
                SELECT organization_id FROM organization_members WHERE user_id=?
            ) AND status='pending'
            """,
            (status, admin_id, status, user_id),
        )
        connection.execute(
            """
            UPDATE organizations SET status='active', updated_at=CURRENT_TIMESTAMP
            WHERE id IN (SELECT organization_id FROM organization_members WHERE user_id=?)
              AND status='pending' AND ?=1
            """,
            (user_id, int(approve)),
        )


def list_organizations(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        rows = connection.execute(
            """
            SELECT o.*, COUNT(CASE WHEN om.status='active' THEN 1 END) AS member_count
            FROM organizations o LEFT JOIN organization_members om ON om.organization_id=o.id
            GROUP BY o.id ORDER BY o.name
            """
        ).fetchall()
        return [dict(row) for row in rows]


def save_organization(values, organization_id=None, admin_id=None):
    name = (values.get("name") or "").strip()
    if not name:
        raise ValueError("El nombre es obligatorio.")
    fields = (
        name, (values.get("organization_type") or "company"),
        (values.get("description") or "").strip(),
        (values.get("website") or "").strip(),
        (values.get("country") or "").strip(),
        (values.get("city") or "").strip(),
    )
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        if organization_id:
            connection.execute(
                """
                UPDATE organizations SET name=?,organization_type=?,description=?,
                    website=?,country=?,city=?,updated_at=CURRENT_TIMESTAMP WHERE id=?
                """,
                (*fields, organization_id),
            )
            return organization_id
        organization_id = new_id()
        connection.execute(
            """
            INSERT INTO organizations
              (id,name,legal_name,organization_type,description,website,country,city,status)
            VALUES (?,?,?, ?,?,?,?,?,'active')
            """,
            (organization_id, name, name, *fields[1:]),
        )
        return organization_id


def set_organization_status(organization_id, status, admin_id):
    if status not in ("active", "suspended", "rejected", "pending"):
        raise ValueError("Estado de organización no válido.")
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        connection.execute(
            "UPDATE organizations SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, organization_id),
        )


def list_users_for_admin(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return [dict(r) for r in connection.execute(
            """
            SELECT u.id,u.full_name,u.email,u.status,u.created_at,
                   u.registration_type,
                   GROUP_CONCAT(DISTINCT mp.code) AS memberships,
                   EXISTS (SELECT 1 FROM user_grants g
                           WHERE g.user_id=u.id AND g.grant_type='publish') AS can_publish,
                   EXISTS (SELECT 1 FROM user_admin_roles ar
                           WHERE ar.user_id=u.id) AS is_admin
            FROM users u
            LEFT JOIN user_memberships um ON um.user_id=u.id
            LEFT JOIN membership_plans mp ON mp.id=um.plan_id
            GROUP BY u.id ORDER BY u.created_at DESC
            """
        ).fetchall()]


def set_member_status(user_id, status, admin_id=None):
    if status not in ("active", "suspended", "rejected", "pending"):
        raise ValueError("Estado no válido.")
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        if status == "active":
            user = connection.execute(
                "SELECT id FROM users WHERE id=?", (user_id,)
            ).fetchone()
            if not user:
                raise ValueError("La cuenta ya no existe.")
        connection.execute(
            "UPDATE users SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, user_id),
        )


def delete_user(user_id, admin_id=None, reason=""):
    """Permanently delete an account and the data that depends on it."""
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        if user_id == admin_id:
            raise ValueError("No puedes eliminar tu propia cuenta.")
        user = connection.execute(
            "SELECT id,email,full_name FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not user:
            raise ValueError("La cuenta ya no existe.")
        if _is_admin(connection, user_id):
            raise ValueError(
                "No se puede eliminar una cuenta administradora. "
                "Retira primero su rol administrativo."
            )
        organization_ids = [row["organization_id"] for row in connection.execute(
            "SELECT organization_id FROM organization_members WHERE user_id=?",
            (user_id,),
        ).fetchall()]
        try:
            connection.execute("DELETE FROM users WHERE id=?", (user_id,))
        except sqlite3.IntegrityError:
            raise ValueError(
                "La cuenta tiene compras registradas y no puede eliminarse. "
                "Suspéndela en su lugar."
            )
        # A pending organization created at registration is orphaned once
        # its only member is gone.
        for organization_id in organization_ids:
            connection.execute(
                """
                DELETE FROM organizations
                WHERE id=? AND status='pending'
                  AND NOT EXISTS (SELECT 1 FROM organization_members
                                  WHERE organization_id=organizations.id)
                """,
                (organization_id,),
            )
        connection.execute(
            """
            INSERT INTO audit_logs (id,user_id,action,entity_type,entity_id,details)
            VALUES (?,?,'user.deleted','user',?,?)
            """,
            (
                new_id(), admin_id, user_id,
                f"{user['full_name']} <{user['email']}>"
                + (f" · motivo: {reason.strip()}" if reason and reason.strip() else ""),
            ),
        )


def add_organization_member(user_id, organization_id, role="member", admin_id=None):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        user = connection.execute(
            "SELECT id FROM users WHERE id=? AND status='active'",
            (user_id,),
        ).fetchone()
        org = connection.execute(
            "SELECT id FROM organizations WHERE id=? AND status='active'",
            (organization_id,),
        ).fetchone()
        if not user or not org:
            raise ValueError("Selecciona una cuenta y organización activas.")
        other_membership = connection.execute(
            """
            SELECT 1 FROM organization_members
            WHERE user_id=? AND organization_id<>? AND status IN ('active','pending')
            LIMIT 1
            """,
            (user_id, organization_id),
        ).fetchone()
        if other_membership:
            raise ValueError(
                "El usuario ya pertenece a otra organización. "
                "Quítalo de esa organización antes de asignarlo a una nueva."
            )
        connection.execute(
            """
            INSERT INTO organization_members
              (id,organization_id,user_id,organization_role,status,joined_at)
            VALUES (?,?,?,?,'active',CURRENT_TIMESTAMP)
            ON CONFLICT(organization_id,user_id) DO UPDATE SET
              organization_role=excluded.organization_role,status='active',
              joined_at=COALESCE(organization_members.joined_at,CURRENT_TIMESTAMP)
            """,
            (new_id(), organization_id, user_id, role),
        )


def remove_organization_member(organization_id, user_id, admin_id=None):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        connection.execute(
            "DELETE FROM organization_members WHERE organization_id=? AND user_id=?",
            (organization_id, user_id),
        )


def list_organization_members(organization_id, viewer_id):
    with database_connection() as connection:
        _require_active_user(connection, viewer_id)
        if not _is_admin(connection, viewer_id):
            member = connection.execute(
                """
                SELECT 1 FROM organization_members
                WHERE organization_id=? AND user_id=? AND status='active'
                """,
                (organization_id, viewer_id),
            ).fetchone()
            if not member:
                raise PermissionError("No tienes acceso a los integrantes de esta organización.")
        is_admin = _is_admin(connection, viewer_id)
        return [dict(r) for r in connection.execute(
            """
            SELECT om.id,om.user_id,om.organization_role,om.status,om.joined_at,
                   u.full_name,CASE WHEN ?=1 THEN u.email ELSE NULL END AS email
            FROM organization_members om JOIN users u ON u.id=om.user_id
            WHERE om.organization_id=? ORDER BY u.full_name
            """,
            (int(is_admin), organization_id),
        ).fetchall()]


def list_moderation_queue(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        projects = [dict(r) for r in connection.execute(
            """
            SELECT id,title,description,status,visibility,created_at,'opportunity' AS kind
            FROM projects WHERE status='pending_approval' ORDER BY created_at
            """
        ).fetchall()]
        events = [dict(r) for r in connection.execute(
            """
            SELECT id,title,description,status,visibility,created_at,'event' AS kind
            FROM events WHERE status='pending_approval' ORDER BY created_at
            """
        ).fetchall()]
        challenges = [dict(r) for r in connection.execute(
            """
            SELECT id,title,description,status,visibility,created_at,'challenge' AS kind
            FROM challenges WHERE status='pending_approval' ORDER BY created_at
            """
        ).fetchall()]
        return projects + events + challenges


def moderate_item(admin_id, kind, item_id, approve=True):
    table = {
        "opportunity": "projects", "event": "events", "challenge": "challenges",
    }.get(kind)
    if not table:
        raise ValueError("Tipo de publicación no válido.")
    status = "published" if approve else "rejected"
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        connection.execute(
            f"""
            UPDATE {table} SET status=?,approved_by=?,approved_at=CURRENT_TIMESTAMP,
                published_at=CASE WHEN ?='published' THEN CURRENT_TIMESTAMP ELSE published_at END,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=? AND status='pending_approval'
            """,
            (status, admin_id, status, item_id),
        )
