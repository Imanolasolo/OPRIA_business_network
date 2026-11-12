import streamlit as st

from database_operations.mvp import get_publishing_status
from database_operations.notifications import (
    PAID_REQUEST,
    PUBLISH_REQUEST,
    REGISTRATION_ROLE_LABELS,
    build_request_whatsapp_url,
    request_access,
)


def render_publish_gate(user, key):
    """Return True when the user may publish; otherwise show how to request access."""
    status = get_publishing_status(user["id"])
    if status["granted"]:
        return True
    role = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "miembro")
    if status["eligible"]:
        st.info("Para publicar necesitas el permiso de OPRIA. Lo coordinamos por WhatsApp.")
        kind = PUBLISH_REQUEST
        label = "Solicitar permiso para publicar"
    else:
        st.info(
            "Tu tipo de cuenta es de consulta. Si quieres acceder a contenido "
            "de pago, lo coordinamos por WhatsApp."
        )
        kind = PAID_REQUEST
        label = "Solicitar acceso a contenido de pago"
    if st.button(label, key=f"{key}_request"):
        try:
            request_access(user["id"], kind)
            st.success("Solicitud enviada al admin. Continúa la conversación por WhatsApp.")
        except PermissionError as error:
            st.warning(str(error))
    st.link_button("Abrir WhatsApp", build_request_whatsapp_url(kind, role))
    return False
