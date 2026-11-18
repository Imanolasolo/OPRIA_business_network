
"""
modules/auth/session.py

Database-backed authentication session management.
"""

from datetime import datetime, timedelta, timezone

import streamlit as st

from config import SESSION_TIMEOUT_MINUTES
from database.connection import get_connection


AUTH_USER_KEY = "authenticated_user_id"
LAST_ACTIVITY_KEY = "last_activity"
CURRENT_VIEW_KEY = "current_view"
DASHBOARD_MODULE_KEY = "dashboard_module"


def initialize_session():

    defaults = {
        AUTH_USER_KEY: None,
        LAST_ACTIVITY_KEY: None,
        CURRENT_VIEW_KEY: "landing",
        DASHBOARD_MODULE_KEY: None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clear_authentication_session():

    st.session_state[AUTH_USER_KEY] = None
    st.session_state[LAST_ACTIVITY_KEY] = None
    st.session_state[DASHBOARD_MODULE_KEY] = None
    st.session_state[CURRENT_VIEW_KEY] = "landing"


def is_session_expired():

    last_activity = st.session_state.get(LAST_ACTIVITY_KEY)

    if not last_activity:
        return False

    if isinstance(last_activity, str):
        last_activity = datetime.fromisoformat(last_activity)

    if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=timezone.utc)

    expiry = timedelta(minutes=SESSION_TIMEOUT_MINUTES)

    return datetime.now(timezone.utc) - last_activity > expiry


def update_last_activity():

    st.session_state[LAST_ACTIVITY_KEY] = (
        datetime.now(timezone.utc).isoformat()
    )


def login_user(user_id):

    initialize_session()

    st.session_state[AUTH_USER_KEY] = user_id
    st.session_state[DASHBOARD_MODULE_KEY] = None

    update_last_activity()


def logout():

    clear_authentication_session()
    st.rerun()


def get_authenticated_user():

    initialize_session()

    user_id = st.session_state.get(AUTH_USER_KEY)

    if not user_id:
        return None

    if is_session_expired():
        clear_authentication_session()
        return None

    connection = get_connection()

    try:
        user = connection.execute(
            """
            SELECT
                id,
                email,
                full_name,
                registration_type,
                status
            FROM users
            WHERE id = ?
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

        if not user:
            clear_authentication_session()
            return None

        if user["status"] != "active":
            clear_authentication_session()
            return None

        admin_roles = connection.execute(
            """
            SELECT role
            FROM user_admin_roles
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchall()

        organizations = connection.execute(
            """
            SELECT
                o.id,
                o.name,
                om.organization_role
            FROM organization_members om
            JOIN organizations o
                ON o.id = om.organization_id
            WHERE om.user_id = ?
              AND om.status = 'active'
              AND o.status = 'active'
            ORDER BY o.name
            """,
            (user_id,),
        ).fetchall()

        user_data = dict(user)

        user_data["admin_roles"] = [
            row["role"] for row in admin_roles
        ]

        user_data["organizations"] = [
            dict(row) for row in organizations
        ]

        # A user belongs to at most one organization.
        user_data["organization"] = (
            user_data["organizations"][0]
            if user_data["organizations"]
            else None
        )

        associate = connection.execute(
            """
            SELECT o.id, o.name
            FROM institution_associates ia
            JOIN organizations o ON o.id = ia.organization_id
            WHERE ia.user_id = ? AND o.status = 'active'
            """,
            (user_id,),
        ).fetchone()
        user_data["associate"] = dict(associate) if associate else None

        # The dashboard is decided by the account, never by a selector.
        user_data["dashboard"] = (
            "admin" if user_data["admin_roles"] else "user"
        )

        update_last_activity()

        return user_data

    finally:
        connection.close()


def get_active_organizations():

    user = get_authenticated_user()

    if not user:
        return []

    return user["organizations"]


