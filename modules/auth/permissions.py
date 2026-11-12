
from database.connection import database_connection


# =========================================================
# MEMBERSHIP PERMISSIONS
# =========================================================

MEMBERSHIP_PERMISSIONS = {

    "base": {
        "dashboard.access",
        "profile.manage",
        "network.directory.view",
        "network.connection.request",
        "network.introduction.request",
        "events.view",
        "events.register",
        "projects.view.public",
        "projects.collaboration.request"
    },

    "business": {
        "dashboard.access",
        "profile.manage",
        "network.directory.view",
        "network.directory.advanced",
        "network.connection.request",
        "network.introduction.request",
        "events.view",
        "events.register",
        "projects.view.public",
        "projects.view.partners",
        "projects.collaboration.request",
        "projects.propose",
        "network.partner.search",
        "network.opria.introduction.request"
    },

    "executive": {
        "dashboard.access",
        "profile.manage",
        "network.directory.view",
        "network.directory.advanced",
        "network.connection.request",
        "network.introduction.request",
        "events.view",
        "events.register",
        "projects.view.public",
        "projects.view.partners",
        "projects.view.executive",
        "projects.collaboration.request",
        "projects.propose",
        "network.partner.search",
        "network.opria.introduction.request",
        "network.executive.access",
        "network.priority.introduction",
        "events.private.access",
        "projects.executive.access"
    }
}


# =========================================================
# ORGANIZATION ROLE PERMISSIONS
# =========================================================

ORGANIZATION_ROLE_PERMISSIONS = {

    "owner": {
        "organization.workspace.access",
        "organization.profile.view",
        "organization.profile.manage",
        "organization.members.view",
        "organization.members.manage",
        "organization.publications.manage",
        "organization.opportunities.manage"
    },

    "admin": {
        "organization.workspace.access",
        "organization.profile.view",
        "organization.profile.manage",
        "organization.members.view",
        "organization.members.manage",
        "organization.publications.manage",
        "organization.opportunities.manage"
    },

    "manager": {
        "organization.workspace.access",
        "organization.profile.view",
        "organization.members.view",
        "organization.publications.manage",
        "organization.opportunities.manage"
    },

    "member": {
        "organization.workspace.access",
        "organization.profile.view"
    }
}


# =========================================================
# ADMIN ROLE PERMISSIONS
# =========================================================

ADMIN_ROLE_PERMISSIONS = {

    "superadmin": {
        "admin.dashboard.access",
        "admin.users.manage",
        "admin.organizations.manage",
        "admin.memberships.manage",
        "admin.projects.manage",
        "admin.events.manage",
        "admin.introductions.manage",
        "admin.moderation.manage",
        "admin.roles.manage",
        "admin.settings.manage",
        "admin.audit.view"
    },

    "admin": {
        "admin.dashboard.access",
        "admin.users.manage",
        "admin.organizations.manage",
        "admin.memberships.manage",
        "admin.projects.manage",
        "admin.events.manage",
        "admin.introductions.manage",
        "admin.moderation.manage",
        "admin.audit.view"
    },

    "moderator": {
        "admin.dashboard.access",
        "admin.projects.manage",
        "admin.events.manage",
        "admin.moderation.manage"
    }
}


# =========================================================
# MEMBERSHIP RANKING
# =========================================================

MEMBERSHIP_RANK = {
    "base": 1,
    "business": 2,
    "executive": 3
}


# =========================================================
# GET ACTIVE USER
# =========================================================

def get_active_user(user_id):
    """
    Retrieves an active user.

    Returns None if the account is not authorized.
    """

    with database_connection() as connection:

        user = connection.execute(
            """
            SELECT
                id,
                email,
                full_name,
                status
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if not user:
            return None

        if user["status"] != "active":
            return None

        return dict(user)


# =========================================================
# GET ACTIVE INDIVIDUAL MEMBERSHIPS
# =========================================================

def get_individual_memberships(user_id):
    """
    Returns all currently active individual memberships.
    """

    with database_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                um.id,
                um.plan_id,
                mp.code AS plan_code,
                mp.name AS plan_name,
                um.starts_at,
                um.expires_at
            FROM user_memberships um
            JOIN membership_plans mp
                ON mp.id = um.plan_id
            WHERE um.user_id = ?
            AND um.status = 'active'
            AND (
                um.starts_at IS NULL
                OR datetime(um.starts_at) <= CURRENT_TIMESTAMP
            )
            AND (
                um.expires_at IS NULL
                OR datetime(um.expires_at) > CURRENT_TIMESTAMP
            )
            ORDER BY
                CASE mp.code
                    WHEN 'executive' THEN 3
                    WHEN 'business' THEN 2
                    WHEN 'base' THEN 1
                    ELSE 0
                END DESC
            """,
            (user_id,)
        ).fetchall()

        return [
            dict(row) for row in rows
        ]


# =========================================================
# GET ACTIVE ADMIN ROLES
# =========================================================

def get_admin_roles(user_id):
    """
    Returns administrative roles assigned by OPRIA.
    """

    with database_connection() as connection:

        rows = connection.execute(
            """
            SELECT role
            FROM user_admin_roles
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchall()

        return [
            row["role"] for row in rows
        ]


# =========================================================
# GET ORGANIZATION ACCESS
# =========================================================

def get_organization_access(user_id, organization_id):
    """
    Retrieves the user's active membership and role
    within a specific organization.

    Corporate benefits are only returned when the
    organization itself has an active membership.
    """

    with database_connection() as connection:

        organization = connection.execute(
            """
            SELECT
                o.id,
                o.name,
                om.organization_role
            FROM organization_members om
            JOIN organizations o
                ON o.id = om.organization_id
            WHERE om.user_id = ?
            AND om.organization_id = ?
            AND om.status = 'active'
            AND o.status = 'active'
            LIMIT 1
            """,
            (user_id, organization_id)
        ).fetchone()

        if not organization:
            return None

        membership = connection.execute(
            """
            SELECT
                om.id,
                mp.code AS plan_code,
                mp.name AS plan_name,
                om.starts_at,
                om.expires_at
            FROM organization_memberships om
            JOIN membership_plans mp
                ON mp.id = om.plan_id
            WHERE om.organization_id = ?
            AND om.status = 'active'
            AND (
                om.starts_at IS NULL
                OR datetime(om.starts_at) <= CURRENT_TIMESTAMP
            )
            AND (
                om.expires_at IS NULL
                OR datetime(om.expires_at) > CURRENT_TIMESTAMP
            )
            ORDER BY
                CASE mp.code
                    WHEN 'executive' THEN 3
                    WHEN 'business' THEN 2
                    WHEN 'base' THEN 1
                    ELSE 0
                END DESC
            LIMIT 1
            """,
            (organization_id,)
        ).fetchone()

        benefits = []

        if membership:

            benefit_rows = connection.execute(
                """
                SELECT benefit_code
                FROM organization_member_benefits
                WHERE organization_membership_id = ?
                AND enabled = 1
                """,
                (membership["id"],)
            ).fetchall()

            benefits = [
                row["benefit_code"]
                for row in benefit_rows
            ]

        return {
            "organization": dict(organization),
            "membership": dict(membership) if membership else None,
            "benefits": benefits
        }


# =========================================================
# GET EFFECTIVE PERMISSIONS
# =========================================================

def get_effective_permissions(user_id, organization_id=None):
    """
    Calculates the effective permissions of a user.

    Individual membership:
        Applies to the user's personal workspace.

    Corporate membership:
        Applies only within the selected organization
        and only through explicitly enabled benefits.

    Administrative roles:
        Are independent from commercial memberships.
    """

    user = get_active_user(user_id)

    if not user:
        return {
            "authorized": False,
            "permissions": set(),
            "membership": None,
            "admin_roles": [],
            "organization": None
        }

    permissions = set()

    # -----------------------------------------------------
    # INDIVIDUAL MEMBERSHIP
    # -----------------------------------------------------

    individual_memberships = get_individual_memberships(
        user_id
    )

    selected_membership = None

    for membership in individual_memberships:

        plan_code = membership["plan_code"]

        plan_permissions = MEMBERSHIP_PERMISSIONS.get(
            plan_code,
            set()
        )

        permissions.update(plan_permissions)

        if selected_membership is None:
            selected_membership = membership

    # -----------------------------------------------------
    # ADMINISTRATIVE PERMISSIONS
    # -----------------------------------------------------

    admin_roles = get_admin_roles(user_id)

    for role in admin_roles:

        role_permissions = ADMIN_ROLE_PERMISSIONS.get(
            role,
            set()
        )

        permissions.update(role_permissions)

    # -----------------------------------------------------
    # ORGANIZATION PERMISSIONS
    # -----------------------------------------------------

    organization_data = None

    if organization_id:

        organization_data = get_organization_access(
            user_id,
            organization_id
        )

        if organization_data:

            organization_role = (
                organization_data["organization"]
                ["organization_role"]
            )

            role_permissions = (
                ORGANIZATION_ROLE_PERMISSIONS.get(
                    organization_role,
                    set()
                )
            )

            permissions.update(role_permissions)

            # Corporate membership benefits
            for benefit in organization_data["benefits"]:
                permissions.add(benefit)

    return {
        "authorized": True,
        "permissions": permissions,
        "membership": selected_membership,
        "admin_roles": admin_roles,
        "organization": organization_data
    }


# =========================================================
# CHECK PERMISSION
# =========================================================

def has_permission(
    user_id,
    permission,
    organization_id=None
):
    """
    Checks whether a user has a specific permission.
    """

    access = get_effective_permissions(
        user_id,
        organization_id
    )

    if not access["authorized"]:
        return False

    return permission in access["permissions"]


# =========================================================
# REQUIRE PERMISSION
# =========================================================

def require_permission(
    user_id,
    permission,
    organization_id=None
):
    """
    Raises PermissionError if the user does not
    have the requested permission.

    Use this inside protected backend operations.
    """

    if not has_permission(
        user_id,
        permission,
        organization_id
    ):
        raise PermissionError(
            f"Access denied. Required permission: {permission}"
        )

    return True


# =========================================================
# GET MEMBERSHIP LEVEL
# =========================================================

def get_membership_level(user_id):
    """
    Returns the highest active individual membership.
    """

    memberships = get_individual_memberships(user_id)

    if not memberships:
        return None

    return memberships[0]["plan_code"]


# =========================================================
# CHECK ADMIN ACCESS
# =========================================================

def is_admin(user_id):
    """
    Checks whether a user has any OPRIA administrative role.
    """

    roles = get_admin_roles(user_id)

    return bool(roles)


# =========================================================
# CHECK ORGANIZATION ACCESS
# =========================================================

def can_access_organization(user_id, organization_id):
    """
    Checks whether a user belongs to an active organization.
    """

    organization = get_organization_access(
        user_id,
        organization_id
    )

    return organization is not None
