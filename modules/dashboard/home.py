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


def _go(module_key):
    st.session_state[DASHBOARD_MODULE_KEY] = module_key


def _status_panel(user):
    status = get_publishing_status(user["id"])
    role = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "Miembro")
    with st.container(border=True):
        st.markdown(f":red[:material/verified_user:] &nbsp;**Tu acceso · {role}**")
        if not status["eligible"]:
            st.write(
                "Puedes **consultar** contenido de la red. "
                "El contenido de pago se habilita tras coordinarlo con OPRIA por WhatsApp."
            )
            kind, label = PAID_REQUEST, "Pedir contenido de pago"
        elif status["granted"]:
            st.write("Puedes **consultar y publicar** contenido. Tus publicaciones pasan por revisión de OPRIA.")
            return
        else:
            st.write(
                "Puedes **consultar** contenido. Para **publicar** necesitas el permiso de OPRIA, "
                "que se coordina por WhatsApp."
            )
            kind, label = PUBLISH_REQUEST, "Pedir permiso para publicar"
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
    page_header("home", f"Hola, {first_name}", "Resumen de tu actividad en OPRIA Business Network.")

    counts = get_dashboard_counts(user["id"])
    cols = st.columns(4)
    with cols[0]:
        stat_card("card_membership", "Membresía", (counts["membership"] or "Pendiente").title())
    with cols[1]:
        stat_card("group", "Miembros", counts["members"])
    with cols[2]:
        stat_card("work", "Oportunidades", counts["opportunities"])
    with cols[3]:
        stat_card("event", "Eventos", counts["events"])

    left, right = st.columns([3, 2])
    with left:
        _latest(
            "Últimas oportunidades", "work", list_opportunities(user["id"]),
            "Aún no hay oportunidades para tu nivel de acceso.",
        )
        _latest(
            "Próximos eventos", "event", list_events(user["id"]),
            "No hay eventos publicados.", "starts_at",
        )
    with right:
        _status_panel(user)
        with st.container(border=True):
            st.markdown(":red[:material/bolt:] &nbsp;**Accesos rápidos**")
            for key, label, icon in (
                ("profile", "Completar mi perfil", ":material/person:"),
                ("network", "Explorar el directorio", ":material/group:"),
                ("projects", "Ver oportunidades", ":material/work:"),
                ("events", "Ver eventos", ":material/event:"),
            ):
                st.button(
                    label, icon=icon, key=f"quick_{key}", use_container_width=True,
                    on_click=_go, args=(key,),
                )
