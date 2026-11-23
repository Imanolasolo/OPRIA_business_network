import streamlit as st

from database_operations.mvp import list_opportunities, submit_opportunity
from modules.members.publishing import render_publish_gate
from translations import t


def render_projects(user):
    st.caption(t("opportunity.caption"))
    items = list_opportunities(user["id"])
    if not items:
        st.info(t("home.no_opportunities"))
    for item in items:
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            st.caption(" · ".join(filter(None, [
                item.get("category"), item.get("visibility"),
                item.get("organization_name") or item.get("owner_name"),
            ])))
            st.write(item["description"])
            if item.get("required_capabilities"):
                st.write(f"**{t('opportunity.required')}:** {item['required_capabilities']}")
    with st.expander(t("opportunity.propose")):
        if not render_publish_gate(user, "opportunity"):
            return
        with st.form("new_opportunity"):
            title = st.text_input(t("common.title"), key="opportunity_title")
            description = st.text_area(t("common.description"), key="opportunity_description")
            category = st.text_input(t("opportunity.category"), key="opportunity_category")
            capabilities = st.text_input(t("opportunity.required"), key="opportunity_capabilities")
            visibility = st.selectbox(
                t("common.visibility"), ["private", "public", "partners", "executive"], key="opportunity_visibility"
            )
            submitted = st.form_submit_button(t("common.review"))
            if submitted:
                try:
                    submit_opportunity(user["id"], {
                        "title": title, "description": description,
                        "category": category, "required_capabilities": capabilities,
                        "visibility": visibility,
                    })
                    st.success(t("opportunity.sent"))
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))