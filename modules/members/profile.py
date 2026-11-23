import streamlit as st

from database_operations.mvp import get_profile, update_profile
from translations import t


def render_profile(user):
    st.subheader(t("profile.title"))
    current = get_profile(user["id"])
    with st.form("member_profile_form"):
        job_title = st.text_input(t("profile.job"), value=current.get("job_title") or "", key="profile_job")
        biography = st.text_area(t("profile.bio"), value=current.get("biography") or "", key="profile_bio")
        country = st.text_input(t("profile.country"), value=current.get("country") or "", key="profile_country")
        city = st.text_input(t("profile.city"), value=current.get("city") or "", key="profile_city")
        sectors = st.text_input(t("profile.sectors"), value=current.get("sectors") or "", key="profile_sectors")
        specialties = st.text_input(t("profile.specialties"), value=current.get("specialties") or "", key="profile_specialties")
        capabilities = st.text_area(t("profile.capabilities"), value=current.get("capabilities") or "", key="profile_capabilities")
        interests = st.text_area(t("profile.interests"), value=current.get("interests") or "", key="profile_interests")
        website = st.text_input(t("profile.website"), value=current.get("website") or "", key="profile_website")
        linkedin = st.text_input("LinkedIn", value=current.get("linkedin_url") or "")
        directory_visible = st.checkbox(
            t("profile.directory"),
            value=bool(current.get("directory_visible", 1)),
            key="profile_directory_visible",
        )
        contact_visible = st.checkbox(
            t("profile.contact"),
            value=bool(current.get("contact_visible", 0)),
            key="profile_contact_visible",
        )
        if st.form_submit_button(t("profile.save"), type="primary"):
            update_profile(user["id"], {
                "job_title": job_title, "biography": biography, "country": country,
                "city": city, "sectors": sectors, "specialties": specialties,
                "capabilities": capabilities, "interests": interests,
                "website": website, "linkedin_url": linkedin,
                "directory_visible": directory_visible, "contact_visible": contact_visible,
            })
            st.success(t("profile.saved"))