import streamlit as st

from database_operations.mvp import get_publishing_status
from database_operations.notifications import REGISTRATION_ROLE_LABELS
from modules.auth.session import DASHBOARD_MODULE_KEY
from modules.components.sidebar import render_sidebar_header, render_sidebar_logout
from modules.components.theme import page_header
from modules.dashboard.registry import get_visible_modules


def render_user_dashboard(user):
    modules = {module.key: module for module in get_visible_modules(user)}
    keys = list(modules)

    # Reset the selection if it is no longer available for this user.
    if st.session_state.get(DASHBOARD_MODULE_KEY) not in modules:
        st.session_state[DASHBOARD_MODULE_KEY] = keys[0]

    if user.get("associate"):
        role, plan = "Asociado institucional", None
    else:
        role = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "Miembro")
        plan = get_publishing_status(user["id"])["plan"]
    render_sidebar_header(user, role, plan.title() if plan else None)

    with st.sidebar:
        selected = st.radio(
            "Módulos",
            keys,
            format_func=lambda key: f":material/{modules[key].icon}: {modules[key].label}",
            key=DASHBOARD_MODULE_KEY,
            label_visibility="collapsed",
        )
    render_sidebar_logout()

    module = modules[selected]
    if selected not in ("home", "associate_home"):
        page_header(module.icon, module.label)
    module.render(user)
