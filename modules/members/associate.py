import streamlit as st

from database_operations.associates import (
    list_associate_challenges,
    list_associate_opportunities,
    list_associate_resources,
)
from database_operations.showcase import list_public_offers
from modules.auth.session import DASHBOARD_MODULE_KEY
from modules.components.cards import stat_card
from modules.components.showcase import render_showcase
from modules.components.theme import page_header


def _source(item, institution):
    name = item.get("organization_name")
    return name if name == institution else "OPRIA"


def _render_items(items, institution, empty, extra_key=None, extra_label=None):
    if not items:
        st.info(empty)
    for item in items:
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            st.caption(" · ".join(filter(None, [
                item.get("category"), _source(item, institution),
            ])))
            if item.get("description"):
                st.write(item["description"])
            if extra_key and item.get(extra_key):
                st.write(f"**{extra_label}:** {item[extra_key]}")


def render_associate_home(user):
    institution = user["associate"]["name"]
    first_name = user["full_name"].split()[0]
    page_header("home", f"Hola, {first_name}", f"Asociado de {institution}.")
    cols = st.columns(4)
    with cols[0]:
        stat_card("work", "Oportunidades", len(list_associate_opportunities(user["id"])))
    with cols[1]:
        stat_card("emoji_events", "Desafíos", len(list_associate_challenges(user["id"])))
    with cols[2]:
        stat_card("shopping_bag", "Marketplace", len(list_associate_resources(user["id"])))
    with cols[3]:
        stat_card("sell", "Promociones", len(list_public_offers()))
    st.caption(
        "Aquí ves el contenido que aportan tu institución y OPRIA. "
        "Para publicar o contactar con la red, habla con la gestión de tu institución."
    )
    for key, label, icon in (
        ("associate_projects", "Ver oportunidades", ":material/work:"),
        ("associate_challenges", "Ver desafíos", ":material/emoji_events:"),
        ("associate_marketplace", "Ir al marketplace", ":material/shopping_bag:"),
        ("associate_promotions", "Ver promociones y ofertas", ":material/sell:"),
    ):
        st.button(
            label, icon=icon, key=f"quick_{key}", use_container_width=True,
            on_click=lambda target=key: st.session_state.update({DASHBOARD_MODULE_KEY: target}),
        )


def render_associate_opportunities(user):
    st.caption("Oportunidades publicadas por tu institución y por OPRIA.")
    _render_items(
        list_associate_opportunities(user["id"]), user["associate"]["name"],
        "Aún no hay oportunidades disponibles.",
        "required_capabilities", "Capacidades requeridas",
    )


def render_associate_challenges(user):
    st.caption("Desafíos publicados por tu institución y por OPRIA.")
    _render_items(
        list_associate_challenges(user["id"]), user["associate"]["name"],
        "Aún no hay desafíos disponibles.",
        "required_capabilities", "Capacidades requeridas",
    )


def render_associate_marketplace(user):
    st.caption("Recursos y servicios aportados por tu institución y por OPRIA.")
    items = list_associate_resources(user["id"])
    _render_items(items, user["associate"]["name"], "Aún no hay recursos en el marketplace.")


def render_associate_promotions(user):
    render_showcase()
