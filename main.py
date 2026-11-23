import streamlit as st

from config import APP_NAME
from database.connection import initialize_database, check_database
from database.seed import create_initial_superadmin

from modules.landing.home import render_landing
from modules.auth.login import render_login
from modules.auth.register import render_register
from modules.auth.session import (
    initialize_session,
    get_authenticated_user,
)

from modules.components.theme import apply_theme, render_hero
from modules.dashboard.user_dashboard import render_user_dashboard
from modules.admin.dashboard import render_admin_dashboard
from translations import render_language_buttons, t


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon=":material/hub:",
    layout="wide",
    initial_sidebar_state="auto",
)


# =========================================================
# SESSION INITIALIZATION
# =========================================================

initialize_session()
initialize_database()
check_database()

try:
    bootstrap_secrets = {
        key: st.secrets[key]
        for key in ("BOOTSTRAP_ADMIN_EMAIL", "BOOTSTRAP_ADMIN_PASSWORD", "BOOTSTRAP_ADMIN_NAME")
        if key in st.secrets
    }
except FileNotFoundError:
    bootstrap_secrets = {}

create_initial_superadmin(bootstrap_secrets)

if "current_view" not in st.session_state:
    st.session_state.current_view = "landing"


def navigate(view):
    """Change the current application view."""
    st.session_state.current_view = view
    st.rerun()


user = get_authenticated_user()


# =========================================================
# PUBLIC NAVIGATION
# =========================================================

def render_public_navigation():
    _, col2, col3, language_col = st.columns([4, 1.3, 1.3, 1.5])

    with col2:
        if st.button(t("navigation.login"), icon=":material/login:", use_container_width=True):
            navigate("login")

    with col3:
        if st.button(
            t("navigation.join"), icon=":material/person_add:", type="primary",
            use_container_width=True,
        ):
            navigate("register")

    with language_col:
        render_language_buttons("public")


def render_auth_page(render_form, title_html, subtitle):
    _, center, _ = st.columns([1, 2, 1])
    with center:
        render_hero(title_html, subtitle)
        if st.button(t("navigation.back"), icon=":material/arrow_back:"):
            navigate("landing")
        render_form()


# =========================================================
# APPLICATION ROUTER
# =========================================================

def main():
    apply_theme()
    current_view = st.session_state.current_view

    # -----------------------------------------------------
    # PUBLIC AREA
    # -----------------------------------------------------

    if user is None:

        render_public_navigation()
        if current_view == "landing":
            render_landing()

        elif current_view == "login":
            render_auth_page(
                render_login,
                t("auth.login.title"),
                t("auth.login.subtitle"),
            )

        elif current_view == "register":
            render_auth_page(
                render_register,
                t("auth.register.title"),
                t("auth.register.subtitle"),
            )

        else:
            navigate("landing")

        return

    # -----------------------------------------------------
    # DASHBOARD ROUTING (decided by the account at login)
    # -----------------------------------------------------

    if user["dashboard"] == "admin":
        render_admin_dashboard(user)
    else:
        render_user_dashboard(user)


if __name__ == "__main__":
    main()
