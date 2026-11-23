import streamlit as st

from database_operations.mvp import get_publishing_status
from modules.auth.session import DASHBOARD_MODULE_KEY
from modules.components.sidebar import render_sidebar_header, render_sidebar_logout
from modules.components.theme import page_header
from modules.dashboard.registry import get_visible_modules
from translations import t

MODULE_LABEL_KEYS = {
    "associate_home": "home",
    "associate_projects": "projects",
    "associate_challenges": "challenges",
    "associate_marketplace": "marketplace",
    "associate_promotions": "promotions",
}


def module_label(module):
    return t(f"dashboard.{MODULE_LABEL_KEYS.get(module.key, module.key)}")


def render_user_dashboard(user):
    modules = {module.key: module for module in get_visible_modules(user)}
    keys = list(modules)
    labels = {key: module_label(module) for key, module in modules.items()}

    # Reset the selection if it is no longer available for this user.
    if st.session_state.get(DASHBOARD_MODULE_KEY) not in modules:
        st.session_state[DASHBOARD_MODULE_KEY] = keys[0]

    if user.get("associate"):
        role, plan = t("dashboard.institutional_associate"), None
    else:
        role_key = {
            "individual": "auth.individual",
            "business": "auth.business",
            "organization": "auth.organization",
        }.get(user.get("registration_type"), "dashboard.member")
        role = t(role_key)
        plan = get_publishing_status(user["id"])["plan"]
    render_sidebar_header(user, role, plan.title() if plan else None)

    with st.sidebar:
        selected = st.radio(
            t("dashboard.modules"),
            keys,
            format_func=lambda key: f":material/{modules[key].icon}: {labels[key]}",
            key=DASHBOARD_MODULE_KEY,
            label_visibility="collapsed",
        )
    render_sidebar_logout()

    module = modules[selected]
    if selected not in ("home", "associate_home"):
        page_header(module.icon, labels[selected])
    module.render(user)
