import streamlit as st

from database_operations.notifications import build_opria_project_whatsapp_url
from database_operations.opria_projects import (
    PROJECT_TYPES,
    confirm_completion_as_requester,
    list_my_opria_projects,
    submit_opria_project,
)
from modules.components.cards import chips
from modules.components.theme import page_header

STATUS_LABELS = {
    "requested": "Solicitado",
    "in_conversation": "En conversación con OPRIA",
    "proposal_sent": "Propuesta enviada",
    "in_progress": "En curso",
    "completed": "Completado",
    "discarded": "Descartado",
}


def _request_form(user):
    organization = user.get("organization")
    can_use_org = bool(organization) and organization.get("organization_role") in ("owner", "admin")
    with st.form("opria_project_form"):
        project_type = st.selectbox("Tipo de proyecto", PROJECT_TYPES)
        title = st.text_input("Título del proyecto")
        description = st.text_area("¿Qué quieres lograr?")
        timeline = st.text_input("Plazo deseado (opcional)")
        on_behalf = False
        if can_use_org:
            on_behalf = st.checkbox(f"Solicitar en nombre de {organization['name']}")
        st.caption("El presupuesto y el alcance final se definen con OPRIA por WhatsApp.")
        if st.form_submit_button("Registrar y hablar con OPRIA", type="primary"):
            try:
                submit_opria_project(
                    user["id"],
                    {
                        "project_type": project_type, "title": title,
                        "description": description, "timeline": timeline,
                    },
                    organization["id"] if on_behalf else None,
                )
                st.session_state["opria_project_wa"] = build_opria_project_whatsapp_url(
                    project_type, title, description, user["full_name"]
                )
            except (ValueError, PermissionError) as error:
                st.warning(str(error))
    wa_url = st.session_state.get("opria_project_wa")
    if wa_url:
        st.success("Solicitud registrada. Escribe ahora a OPRIA por WhatsApp para definir el proyecto.")
        st.link_button("Hablar con OPRIA por WhatsApp", wa_url, icon=":material/chat:", type="primary")


def _mine(user):
    projects = list_my_opria_projects(user["id"])
    if not projects:
        st.info("Aún no has solicitado proyectos con OPRIA.")
    for project in projects:
        with st.container(border=True):
            st.markdown(f"### {project['title']}")
            chips(
                project["project_type"], STATUS_LABELS.get(project["status"], project["status"]),
                project.get("organization_name"),
            )
            st.write(project["description"])
            if project.get("timeline"):
                st.caption(f":material/schedule: Plazo deseado: {project['timeline']}")
            if project["status"] in ("requested", "in_conversation", "proposal_sent"):
                st.link_button(
                    "Continuar por WhatsApp",
                    build_opria_project_whatsapp_url(
                        project["project_type"], project["title"],
                        project["description"], user["full_name"],
                    ),
                    icon=":material/chat:",
                )
            if project["status"] == "in_progress":
                st.caption(
                    f"Cierre: OPRIA {'confirmó' if project['opria_confirmed_at'] else 'pendiente'} · "
                    f"Tú {'confirmaste' if project['requester_confirmed_at'] else 'pendiente'}"
                )
                if not project["requester_confirmed_at"] and st.button(
                    "Confirmar que el proyecto está completado",
                    key=f"confirm_project_{project['id']}", type="primary",
                ):
                    confirm_completion_as_requester(user["id"], project["id"])
                    st.rerun()


def render_opria_projects(user):
    page_header(
        "handshake", "Proyectos con OPRIA",
        "Cuéntanos qué quieres construir y lo definimos juntos por WhatsApp.",
    )
    new_tab, mine_tab = st.tabs(["Solicitar proyecto", "Mis proyectos con OPRIA"])
    with new_tab:
        _request_form(user)
    with mine_tab:
        _mine(user)
