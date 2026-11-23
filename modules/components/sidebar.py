import streamlit as st

from modules.auth.session import clear_authentication_session
from modules.components.cards import chips
from translations import render_language_buttons, t


def render_sidebar_header(user, role_label, plan=None):
    """Identity card shown at the top of the sidebar."""
    with st.sidebar:
        with st.container(border=True):
            st.markdown(f"**{user['full_name']}**")
            st.caption(user["email"])
            chips(role_label, plan, red=(role_label,))


def render_sidebar_logout():
    with st.sidebar:
        st.divider()
        render_language_buttons("sidebar")
        # Callbacks run before the script, so the widget-bound state can be reset.
        st.button(
            t("navigation.logout"), icon=":material/logout:", use_container_width=True,
            on_click=clear_authentication_session,
        )
