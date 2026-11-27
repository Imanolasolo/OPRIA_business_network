import streamlit as st

from database_operations.showcase import (
    CATEGORIES, PRICING, STATUSES, list_admin_offers, save_offer,
)


def _form(admin_id, offer=None):
    offer = offer or {}
    offer_id = offer.get("id")
    with st.form(f"showcase_form_{offer_id or 'new'}", clear_on_submit=not offer_id):
        title = st.text_input("Título", value=offer.get("title", ""), max_chars=200)
        description = st.text_area(
            "Descripción", value=offer.get("description", ""), max_chars=5000
        )
        category = st.selectbox(
            "Categoría", list(CATEGORIES), format_func=CATEGORIES.get,
            index=list(CATEGORIES).index(offer.get("category", "webinar")),
        )
        provider = st.text_input(
            "Responsable", value=offer.get("provider", "OPRIA"), max_chars=200
        )
        pricing = st.selectbox(
            "Modalidad", list(PRICING), format_func=PRICING.get,
            index=list(PRICING).index(offer.get("pricing", "free")),
        )
        cents = offer.get("price_cents")
        price = st.text_input(
            "Precio (solo para ofertas de pago)",
            value=f"{cents // 100}.{cents % 100:02d}" if cents is not None else "",
            max_chars=20,
        )
        currency = st.text_input(
            "Moneda (tres letras, por ejemplo EUR o USD)",
            value=offer.get("currency") or "", max_chars=3,
        )
        url = st.text_input(
            "Enlace de información o acceso (opcional)",
            value=offer.get("access_url", ""), max_chars=2000,
        )
        instructions = st.text_area(
            "Instrucciones para solicitar acceso (opcional)",
            value=offer.get("instructions", ""), max_chars=2000,
        )
        st.caption("Indica al menos un enlace o instrucciones. Los pagos se coordinan fuera de la plataforma.")
        status = st.selectbox(
            "Estado", list(STATUSES), format_func=STATUSES.get,
            index=list(STATUSES).index(offer.get("status", "draft")),
        )
        submitted = st.form_submit_button("Guardar oferta", type="primary")
        if submitted:
            try:
                save_offer(admin_id, {
                    "title": title, "description": description, "category": category,
                    "provider": provider, "pricing": pricing, "price": price,
                    "currency": currency, "access_url": url,
                    "instructions": instructions, "status": status,
                }, offer_id)
            except (ValueError, PermissionError) as error:
                st.error(str(error))
            else:
                st.session_state["showcase_saved"] = True
                st.rerun()


def render_admin_showcase(user):
    st.subheader("Escaparate")
    
    # Initialize session flag for showcase if not present
    if "showcase_saved" not in st.session_state:
        st.session_state.showcase_saved = False
    
    if st.session_state.showcase_saved:
        st.success("Oferta guardada.")
        st.session_state.showcase_saved = False
    
    st.caption(
        "Las ofertas publicadas por OPRIA son visibles para todos. "
        "Los borradores solo son visibles en administración."
    )
    with st.expander("Crear oferta", icon=":material/add_circle:"):
        _form(user["id"])
    offers = list_admin_offers(user["id"])
    st.markdown("#### Ofertas de OPRIA")
    if not offers:
        st.info("Todavía no hay ofertas. Crea una para comenzar.")
    for offer in offers:
        with st.expander(
            f"{offer['title']} · {STATUSES[offer['status']]}",
            icon=":material/storefront:",
        ):
            _form(user["id"], offer)
