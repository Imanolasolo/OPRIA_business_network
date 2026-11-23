import streamlit as st

from database_operations.showcase import CATEGORIES, list_public_offers
from translations import t


def render_showcase():
    st.markdown(t("showcase.intro"))
    st.caption(t("showcase.caption"))
    offers = list_public_offers()
    if not offers:
        st.info(t("showcase.empty"))
        return
    for offer in offers:
        with st.container(border=True):
            st.markdown(f"**{offer['title']}**")
            price = (
                t("showcase.free") if offer["pricing"] == "free"
                else f"{offer['price_cents'] // 100}.{offer['price_cents'] % 100:02d} "
                     f"{offer['currency']}"
            )
            st.caption(f"{CATEGORIES[offer['category']]} · {price} · {offer['provider']}")
            st.write(offer["description"])
            if offer["instructions"]:
                st.write(offer["instructions"])
            if offer["access_url"]:
                st.link_button(t("showcase.access"), offer["access_url"])
