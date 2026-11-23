import streamlit as st

from database_operations.mvp import list_events, register_for_event, submit_event
from database_operations.notifications import build_join_whatsapp_url
from modules.members.publishing import render_publish_gate
from translations import t


def render_events(user):
    items = list_events(user["id"])
    if not items:
        st.info(t("events.empty"))
    for item in items:
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            st.caption(" · ".join(filter(None, [
                item.get("starts_at"), item.get("location"),
                item.get("organization_name") or item.get("organizer_name"),
            ])))
            if item.get("description"):
                st.write(item["description"])
            wa_key = f"event_wa_{item['id']}"
            if st.button(t("events.register"), key=f"event_register_{item['id']}"):
                try:
                    state = register_for_event(user["id"], item["id"])
                    st.session_state[wa_key] = True
                    st.success(
                        t("events.registered") if state == "registered"
                        else t("events.waiting")
                    )
                except Exception as error:
                    st.warning(str(error))
            if st.session_state.get(wa_key):
                st.caption(t("events.acceptance"))
                st.link_button(
                    t("auth.whatsapp"),
                    build_join_whatsapp_url("el evento", item["title"], user["full_name"]),
                    icon=":material/chat:",
                )
    with st.expander(t("events.propose")):
        if not render_publish_gate(user, "event"):
            return
        with st.form("new_event"):
            title = st.text_input(t("events.name"), key="event_title")
            description = st.text_area(t("common.description"), key="event_description")
            start = st.text_input(t("events.start"), key="event_start")
            end = st.text_input(t("events.end"), key="event_end")
            location = st.text_input(t("events.location"), key="event_location")
            visibility = st.selectbox(t("common.visibility"), ["public", "members", "partners", "executive", "private"], key="event_visibility")
            if st.form_submit_button(t("common.review")):
                try:
                    submit_event(user["id"], {
                        "title": title, "description": description,
                        "starts_at": start, "ends_at": end, "location": location,
                        "visibility": visibility,
                    })
                    st.success(t("events.sent"))
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))