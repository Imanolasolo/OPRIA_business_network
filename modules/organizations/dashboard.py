import streamlit as st

from database_operations.mvp import list_organization_members


def render_organization_dashboard(user):
    organization = user.get("organization")
    if not organization:
        st.warning("No tienes una organización asignada.")
        return
    st.subheader(organization["name"])
    st.caption(f"Tu rol: {organization['organization_role']}")
    st.info(
        "Durante el MVP, la administración de la organización y sus integrantes "
        "la realiza OPRIA. Esta vista es de consulta."
    )
    members = list_organization_members(organization["id"], user["id"])
    st.metric("Integrantes", sum(1 for member in members if member["status"] == "active"))
    for member in members:
        if member["status"] == "active":
            st.write(f"**{member['full_name']}** · {member['organization_role']}")