import streamlit as st

from database_operations.showcase import CATEGORIES, list_public_offers


def render_showcase():
    st.markdown(
        "**Ideas, conocimientos y soluciones creadas por OPRIA.**\n\n"
        "Descubre webinars, ebooks, aplicaciones y servicios, gratuitos o de pago."
    )
    st.caption(
        "Estas ofertas son públicas. El acceso y los pagos se coordinan "
        "con el responsable de cada oferta; no se procesan en la plataforma."
    )
    offers = list_public_offers()
    if not offers:
        st.info("Aún no hay ofertas públicas en el Escaparate.")
        return
    for offer in offers:
        with st.container(border=True):
            st.markdown(f"**{offer['title']}**")
            price = (
                "Gratis" if offer["pricing"] == "free"
                else f"{offer['price_cents'] // 100}.{offer['price_cents'] % 100:02d} "
                     f"{offer['currency']}"
            )
            st.caption(f"{CATEGORIES[offer['category']]} · {price} · {offer['provider']}")
            st.write(offer["description"])
            if offer["instructions"]:
                st.write(offer["instructions"])
            if offer["access_url"]:
                st.link_button("Más información o acceso", offer["access_url"])
