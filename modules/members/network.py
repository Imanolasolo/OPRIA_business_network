import streamlit as st

from database_operations.mvp import (
    create_connection_request,
    list_connection_requests,
    list_directory,
    respond_connection,
)
from translations import t


def render_network(user):
    st.subheader(t("network.title"))
    search = st.text_input(t("network.search"), key="directory_search")
    members = list_directory(user["id"], search)
    if not members:
        st.caption(t("network.empty"))
    for member in members:
        with st.container(border=True):
            st.markdown(f"**{member['full_name']}**")
            st.caption(" · ".join(filter(None, [member.get("job_title"), member.get("city"), member.get("country")])))
            if member.get("biography"):
                st.write(member["biography"])
            if member.get("sectors"):
                st.write(f"**{t('network.sectors')}:** {member['sectors']}")
            if member.get("connected"):
                st.success(t("network.accepted"))
                if member.get("contact_email"):
                    st.write(f"{t('network.shared')}: {member['contact_email']}")
            else:
                with st.form(f"connection_{member['id']}"):
                    message = st.text_input(t("network.message"), key=f"connection_message_{member['id']}")
                    if st.form_submit_button(t("network.request")):
                        try:
                            create_connection_request(user["id"], member["id"], message)
                            st.success(t("network.sent"))
                        except (ValueError, PermissionError) as error:
                            st.warning(str(error))
    st.divider()
    st.subheader(t("network.connections"))
    for request in list_connection_requests(user["id"]):
        with st.container(border=True):
            st.write(f"**{request['full_name']}** · {request['direction']} · {request['status']}")
            if request.get("message"):
                st.caption(request["message"])
            if request["direction"] == "incoming" and request["status"] == "pending":
                left, right = st.columns(2)
                if left.button(t("network.accept"), key=f"accept_{request['id']}"):
                    respond_connection(user["id"], request["id"], True)
                    st.rerun()
                if right.button(t("network.reject"), key=f"reject_{request['id']}"):
                    respond_connection(user["id"], request["id"], False)
                    st.rerun()