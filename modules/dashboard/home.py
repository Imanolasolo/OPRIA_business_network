import streamlit as st

from database_operations.mvp import (
    get_dashboard_counts,
    get_publishing_status,
    list_events,
    list_opportunities,
)
from database_operations.notifications import (
    PAID_REQUEST,
    PUBLISH_REQUEST,
    REGISTRATION_ROLE_LABELS,
    build_request_whatsapp_url,
)
from modules.auth.session import DASHBOARD_MODULE_KEY
from modules.components.cards import stat_card
from modules.components.theme import page_header
from translations import t


def _go(module_key):
    st.session_state[DASHBOARD_MODULE_KEY] = module_key


def _status_panel(user):
    status = get_publishing_status(user["id"])
    role = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "Miembro")
    with st.container(border=True):
        st.markdown(f":red[:material/verified_user:] &nbsp;**{t('home.access', role=role)}**")
        if not status["eligible"]:
            st.write(t("home.read_only"))
            kind, label = PAID_REQUEST, t("home.request_paid")
        elif status["granted"]:
            st.write(t("home.can_publish"))
            return
        else:
            st.write(t("home.need_permission"))
            kind, label = PUBLISH_REQUEST, t("home.request_publish")
        st.link_button(
            label, build_request_whatsapp_url(kind, role), icon=":material/chat:"
        )


def _latest(title, icon, items, empty, date_key=None):
    with st.container(border=True):
        st.markdown(f":red[:material/{icon}:] &nbsp;**{title}**")
        if not items:
            st.caption(empty)
        for item in items[:4]:
            st.markdown(f"**{item['title']}**")
            detail = item.get(date_key) if date_key else item.get("category")
            if detail:
                st.caption(str(detail))


def render_home(user):
    first_name = user["full_name"].split()[0]
    page_header("home", t("home.greeting", name=first_name), t("home.subtitle"))

    counts = get_dashboard_counts(user["id"])
    cols = st.columns(4)
    with cols[0]:
        stat_card("card_membership", t("home.membership"), (counts["membership"] or t("home.pending")).title())
    with cols[1]:
        stat_card("group", t("home.members"), counts["members"])
    with cols[2]:
        stat_card("work", t("dashboard.projects"), counts["opportunities"])
    with cols[3]:
        stat_card("event", t("dashboard.events"), counts["events"])

    left, right = st.columns([3, 2])
    with left:
        _latest(
            t("home.latest_opportunities"), "work", list_opportunities(user["id"]),
            t("home.no_opportunities"),
        )
        _latest(
            t("home.upcoming_events"), "event", list_events(user["id"]),
            t("home.no_events"), "starts_at",
        )
    with right:
        _status_panel(user)
        with st.container(border=True):
            st.markdown(f":red[:material/bolt:] &nbsp;**{t('home.quick')}**")
            for key, label, icon in (
                ("profile", t("home.complete_profile"), ":material/person:"),
                ("network", t("home.explore"), ":material/group:"),
                ("projects", t("home.view_opportunities"), ":material/work:"),
                ("events", t("home.view_events"), ":material/event:"),
            ):
                st.button(
                    label, icon=icon, key=f"quick_{key}", use_container_width=True,
                    on_click=_go, args=(key,),
                )
