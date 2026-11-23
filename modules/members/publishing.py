import streamlit as st

from database_operations.mvp import get_publishing_status
from database_operations.notifications import (
    PAID_REQUEST,
    PUBLISH_REQUEST,
    REGISTRATION_ROLE_LABELS,
    build_request_whatsapp_url,
    request_access,
)
from translations import t


def render_publish_gate(user, key):
    """Return True when the user may publish; otherwise show how to request access."""
    status = get_publishing_status(user["id"])
    if status["granted"]:
        return True
    role = REGISTRATION_ROLE_LABELS.get(user.get("registration_type"), "miembro")
    if status["eligible"]:
        st.info(t("publish.permission"))
        kind = PUBLISH_REQUEST
        label = t("publish.request")
    else:
        st.info(t("publish.read_only"))
        kind = PAID_REQUEST
        label = t("publish.paid")
    if st.button(label, key=f"{key}_request"):
        try:
            request_access(user["id"], kind)
            st.success(t("publish.sent"))
        except PermissionError as error:
            st.warning(str(error))
    st.link_button(t("publish.open"), build_request_whatsapp_url(kind, role))
    return False
