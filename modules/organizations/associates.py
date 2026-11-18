import streamlit as st

from database_operations.associates import (
    MANAGER_ROLES,
    create_associate,
    list_associates,
    remove_associate,
)

STATUS_LABELS = {
    "pending": "Pendiente de aprobación OPRIA",
    "active": "Acceso concedido",
    "suspended": "Acceso suspendido",
    "rejected": "Acceso rechazado",
}


def can_manage_associates(user):
    organization = user.get("organization")
    return bool(organization) and organization["organization_role"] in MANAGER_ROLES


def render_associates(user):
    organization = user["organization"]
    st.caption(
        "Registra a los asociados de tu institución. Podrán entrar a su panel "
        "solo cuando OPRIA les conceda el acceso."
    )
    with st.expander("Registrar asociado", expanded=False):
        with st.form("new_associate", clear_on_submit=True):
            full_name = st.text_input("Nombre completo")
            email = st.text_input("Correo electrónico")
            password = st.text_input("Contraseña inicial", type="password")
            confirmation = st.text_input("Confirmar contraseña", type="password")
            if st.form_submit_button("Registrar asociado"):
                try:
                    create_associate(
                        user["id"], organization["id"], full_name, email,
                        password, confirmation,
                    )
                    st.success("Asociado registrado. OPRIA revisará su acceso.")
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))

    associates = list_associates(user["id"], organization["id"])
    st.metric("Asociados", len(associates))
    for associate in associates:
        with st.container(border=True):
            st.markdown(f"**{associate['full_name']}** · {associate['email']}")
            st.caption(STATUS_LABELS.get(associate["status"], associate["status"]))
            if st.button("Eliminar", key=f"remove_associate_{associate['id']}"):
                try:
                    remove_associate(user["id"], organization["id"], associate["id"])
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))
