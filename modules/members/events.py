import streamlit as st

from database_operations.mvp import list_events, register_for_event, submit_event
from database_operations.notifications import build_join_whatsapp_url
from modules.members.publishing import render_publish_gate


def render_events(user):
    items = list_events(user["id"])
    if not items:
        st.info("No hay eventos publicados disponibles para tu acceso.")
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
            if st.button("Inscribirme", key=f"event_register_{item['id']}"):
                try:
                    state = register_for_event(user["id"], item["id"])
                    st.session_state[wa_key] = True
                    st.success(
                        "Solicitud registrada." if state == "registered"
                        else "Aforo completo; quedaste en lista de espera."
                    )
                except Exception as error:
                    st.warning(str(error))
            if st.session_state.get(wa_key):
                st.caption("Para que OPRIA acepte tu inscripción, envíale la solicitud por WhatsApp.")
                st.link_button(
                    "Solicitar aceptación por WhatsApp",
                    build_join_whatsapp_url("el evento", item["title"], user["full_name"]),
                    icon=":material/chat:",
                )
    with st.expander("Proponer un evento"):
        if not render_publish_gate(user, "event"):
            return
        with st.form("new_event"):
            title = st.text_input("Nombre del evento")
            description = st.text_area("Descripción")
            start = st.text_input("Inicio (ISO, por ejemplo 2026-12-01 09:00)")
            end = st.text_input("Fin (opcional)")
            location = st.text_input("Ubicación o modalidad")
            visibility = st.selectbox("Visibilidad", ["public", "members", "partners", "executive", "private"])
            if st.form_submit_button("Enviar a revisión"):
                try:
                    submit_event(user["id"], {
                        "title": title, "description": description,
                        "starts_at": start, "ends_at": end, "location": location,
                        "visibility": visibility,
                    })
                    st.success("Evento enviado a moderación OPRIA.")
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))