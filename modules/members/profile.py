import streamlit as st

from database_operations.mvp import get_profile, update_profile


def render_profile(user):
    st.subheader("Mi perfil y privacidad")
    current = get_profile(user["id"])
    with st.form("member_profile_form"):
        job_title = st.text_input("Cargo", value=current.get("job_title") or "")
        biography = st.text_area("Presentación", value=current.get("biography") or "")
        country = st.text_input("País", value=current.get("country") or "")
        city = st.text_input("Ciudad", value=current.get("city") or "")
        sectors = st.text_input("Sectores (separados por coma)", value=current.get("sectors") or "")
        specialties = st.text_input("Especialidades", value=current.get("specialties") or "")
        capabilities = st.text_area("Capacidades", value=current.get("capabilities") or "")
        interests = st.text_area("Intereses de colaboración", value=current.get("interests") or "")
        website = st.text_input("Sitio web", value=current.get("website") or "")
        linkedin = st.text_input("LinkedIn", value=current.get("linkedin_url") or "")
        directory_visible = st.checkbox(
            "Permitir que mi perfil aparezca en el directorio",
            value=bool(current.get("directory_visible", 1)),
        )
        contact_visible = st.checkbox(
            "Permitir que mi correo, sitio web y LinkedIn se compartan con conexiones aceptadas",
            value=bool(current.get("contact_visible", 0)),
        )
        if st.form_submit_button("Guardar perfil", type="primary"):
            update_profile(user["id"], {
                "job_title": job_title, "biography": biography, "country": country,
                "city": city, "sectors": sectors, "specialties": specialties,
                "capabilities": capabilities, "interests": interests,
                "website": website, "linkedin_url": linkedin,
                "directory_visible": directory_visible, "contact_visible": contact_visible,
            })
            st.success("Perfil actualizado.")