
"""
modules/auth/login.py

OPRIA Business Network login.
"""

import sqlite3
import bcrypt
import streamlit as st

from config import MAX_LOGIN_ATTEMPTS
from database_operations.notifications import REGISTRATION_ROLE_LABELS, build_whatsapp_url
from database.connection import get_connection
from modules.auth.session import login_user


ATTEMPT_KEY = "login_attempts"
BLOCKED_KEY = "login_blocked"


def normalize_email(email):
    return (email or "").strip().lower()


def authenticate_user(email, password):
    email = normalize_email(email)

    if not email or not password:
        return False, None, "Invalid email or password."

    if len(password.encode("utf-8")) > 72:
        return False, None, "Invalid email or password."

    connection = get_connection()

    try:
        user = connection.execute(
            """
            SELECT
                id,
                email,
                password_hash,
                full_name,
                status,
                registration_type
            FROM users
            WHERE email = ?
            LIMIT 1
            """,
            (email,),
        ).fetchone()

        if not user:
            return False, None, "Invalid email or password."

        try:
            valid_password = bcrypt.checkpw(
                password.encode("utf-8"),
                user["password_hash"].encode("utf-8"),
            )
        except (ValueError, TypeError):
            valid_password = False

        if not valid_password:
            return False, None, "Invalid email or password."

        return True, dict(user), None

    except sqlite3.Error:
        return False, None, "Unable to authenticate. Please try again."

    finally:
        connection.close()


def register_failed_attempt():
    attempts = st.session_state.get(ATTEMPT_KEY, 0) + 1
    st.session_state[ATTEMPT_KEY] = attempts

    if attempts >= MAX_LOGIN_ATTEMPTS:
        st.session_state[BLOCKED_KEY] = True


def reset_login_attempts():
    st.session_state[ATTEMPT_KEY] = 0
    st.session_state[BLOCKED_KEY] = False


def process_login(email, password):

    if st.session_state.get(BLOCKED_KEY, False):
        st.error(
            "Too many unsuccessful attempts in this session. "
            "Please try again later."
        )
        return

    success, user, error = authenticate_user(email, password)

    if not success:
        register_failed_attempt()
        st.error(error)
        return

    reset_login_attempts()

    if user["status"] == "suspended":
        st.error("Your account has been suspended. Contact OPRIA support.")
        return

    if user["status"] == "rejected":
        st.error("Your registration was rejected. Contact OPRIA support.")
        return

    if user["status"] != "active":
        st.info(
            "Tu cuenta está pendiente de aprobación. Para que OPRIA la acepte, "
            "escríbenos por WhatsApp."
        )
        label = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "miembro")
        st.link_button(
            "Solicitar aceptación por WhatsApp",
            build_whatsapp_url(label),
            icon=":material/chat:",
            type="primary",
            use_container_width=True,
        )
        return

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (user["id"],),
        )
        connection.commit()

    except sqlite3.Error:
        st.error("Unable to complete login. Please try again.")
        return

    finally:
        connection.close()

    login_user(user["id"])

    st.session_state["current_view"] = "dashboard"
    st.rerun()


def render_login():

    st.markdown("### :red[:material/login:] Iniciar sesión")

    with st.form("login_form"):

        email = st.text_input(
            "Email address",
            placeholder="you@company.com",
        )

        password = st.text_input(
            "Password",
            type="password",
        )

        submitted = st.form_submit_button(
            "Sign in",
            use_container_width=True,
            type="primary",
        )

        if submitted:
            process_login(email, password)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Create an account", use_container_width=True):
            st.session_state["current_view"] = "register"
            st.rerun()

    with col2:
        if st.button("Back to home", use_container_width=True):
            st.session_state["current_view"] = "landing"
            st.rerun()
