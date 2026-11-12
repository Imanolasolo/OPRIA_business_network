import streamlit as st

from database_operations.mvp import list_opportunities, submit_opportunity
from modules.members.publishing import render_publish_gate


def render_projects(user):
    st.caption("Solo se muestran publicaciones aprobadas y accesibles para tu membresía.")
    items = list_opportunities(user["id"])
    if not items:
        st.info("Aún no hay oportunidades disponibles para tu nivel de acceso.")
    for item in items:
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            st.caption(" · ".join(filter(None, [
                item.get("category"), item.get("visibility"),
                item.get("organization_name") or item.get("owner_name"),
            ])))
            st.write(item["description"])
            if item.get("required_capabilities"):
                st.write(f"**Capacidades requeridas:** {item['required_capabilities']}")
    with st.expander("Proponer una oportunidad"):
        if not render_publish_gate(user, "opportunity"):
            return
        with st.form("new_opportunity"):
            title = st.text_input("Título")
            description = st.text_area("Descripción")
            category = st.text_input("Categoría")
            capabilities = st.text_input("Capacidades requeridas")
            visibility = st.selectbox(
                "Visibilidad", ["private", "public", "partners", "executive"]
            )
            submitted = st.form_submit_button("Enviar a revisión")
            if submitted:
                try:
                    submit_opportunity(user["id"], {
                        "title": title, "description": description,
                        "category": category, "required_capabilities": capabilities,
                        "visibility": visibility,
                    })
                    st.success("Enviada a moderación OPRIA; aún no será visible.")
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))