import streamlit as st

from database_operations.challenges import (
    confirm_selection_as_challenger,
    list_challenges,
    list_my_challenges,
    list_my_proposals,
    list_presented_proposals,
    submit_challenge,
    submit_proposal,
)
from database_operations.mvp import get_publishing_status
from database_operations.notifications import build_challenge_proposal_whatsapp_url
from modules.components.cards import chips
from modules.members.publishing import render_publish_gate

STATUS_LABELS = {
    "pending_approval": "En revisión",
    "published": "Publicado",
    "closed": "Cerrado",
    "rejected": "Rechazado",
    "submitted": "Enviada",
    "shortlisted": "Presentada al retador",
    "selected": "Seleccionada",
    "discarded": "Descartada",
}


def _owner_label(item):
    return item.get("organization_name") or item.get("owner_name")


def _explore(user, can_propose):
    items = list_challenges(user["id"])
    if not items:
        st.info("Aún no hay desafíos disponibles para tu nivel de acceso.")
    for item in items:
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            chips(item.get("category"), item.get("visibility"), _owner_label(item))
            st.write(item["description"])
            if item.get("required_capabilities"):
                st.write(f"**Capacidades buscadas:** {item['required_capabilities']}")
            if item.get("deadline"):
                st.caption(f":material/schedule: Fecha límite: {item['deadline']}")
            if not can_propose:
                continue
            with st.expander("Presentar mi candidatura al desafío", icon=":material/lightbulb:"):
                with st.form(f"proposal_{item['id']}"):
                    summary = st.text_area("Resumen de tu propuesta")
                    details = st.text_area("Detalles, tiempos y experiencia relevante")
                    if st.form_submit_button("Registrar propuesta"):
                        try:
                            submit_proposal(user["id"], item["id"], summary, details)
                            st.session_state[f"proposal_wa_{item['id']}"] = (
                                build_challenge_proposal_whatsapp_url(
                                    item["title"], summary, user["full_name"]
                                )
                            )
                        except (ValueError, PermissionError) as error:
                            st.warning(str(error))
                wa_url = st.session_state.get(f"proposal_wa_{item['id']}")
                if wa_url:
                    st.success("Propuesta registrada. Envíala ahora a OPRIA por WhatsApp para darle salida.")
                    st.link_button("Enviar a OPRIA por WhatsApp", wa_url, icon=":material/chat:")


def _presented(user):
    presented = list_presented_proposals(user["id"])
    if not presented:
        return
    st.markdown("#### :material/how_to_vote: Propuestas presentadas por OPRIA")
    st.caption(
        "La selección final necesita tu confirmación y la de OPRIA. "
        "Cuando ambas coinciden en la misma propuesta, el desafío se cierra."
    )
    for proposal in presented:
        with st.container(border=True):
            st.markdown(f"**{proposal['challenge_title']}** · {proposal['proposer_name']}")
            st.write(proposal["summary"])
            if proposal.get("details"):
                st.caption(proposal["details"])
            if proposal["status"] == "selected":
                st.success("Propuesta seleccionada.")
                continue
            st.caption(
                f"OPRIA: {'confirmó' if proposal['opria_confirmed_at'] else 'pendiente'} · "
                f"Tú: {'confirmaste' if proposal['challenger_confirmed_at'] else 'pendiente'}"
            )
            if not proposal["challenger_confirmed_at"] and st.button(
                "Confirmar esta propuesta", key=f"challenger_confirm_{proposal['id']}",
                type="primary",
            ):
                try:
                    confirm_selection_as_challenger(user["id"], proposal["id"])
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))


def _mine(user):
    _presented(user)
    st.markdown("#### Mis desafíos")
    for item in list_my_challenges(user["id"]):
        with st.container(border=True):
            st.markdown(f"**{item['title']}**")
            chips(STATUS_LABELS.get(item["status"], item["status"]),
                  f"{item['proposal_count']} propuestas")
    with st.expander("Publicar un desafío", icon=":material/add_circle:"):
        if not render_publish_gate(user, "challenge"):
            return
        with st.form("new_challenge"):
            title = st.text_input("Título del desafío")
            description = st.text_area("¿Qué problema quieres resolver?")
            category = st.text_input("Categoría")
            capabilities = st.text_input("Capacidades buscadas")
            deadline = st.text_input("Fecha límite (opcional, por ejemplo 2026-12-31)")
            visibility = st.selectbox("Visibilidad", ["private", "public", "partners", "executive"])
            organization = user.get("organization")
            as_org = bool(organization) and st.checkbox(
                f"Publicar a nombre de {organization['name']}" if organization else ""
            )
            if st.form_submit_button("Enviar a revisión"):
                try:
                    submit_challenge(user["id"], {
                        "title": title, "description": description,
                        "category": category, "required_capabilities": capabilities,
                        "deadline": deadline, "visibility": visibility,
                    }, organization["id"] if as_org else None)
                    st.success("Enviado a moderación OPRIA; aún no será visible.")
                except (ValueError, PermissionError) as error:
                    st.warning(str(error))


def _proposals(user):
    items = list_my_proposals(user["id"])
    if not items:
        st.info("Todavía no has enviado propuestas.")
    for item in items:
        with st.container(border=True):
            st.markdown(f"**{item['challenge_title']}**")
            chips(STATUS_LABELS.get(item["status"], item["status"]))
            st.write(item["summary"])
            if item["status"] == "submitted" and item["challenge_status"] == "published":
                st.link_button(
                    "Enviar a OPRIA por WhatsApp",
                    build_challenge_proposal_whatsapp_url(
                        item["challenge_title"], item["summary"], user["full_name"]
                    ),
                    icon=":material/chat:",
                )


def render_challenges(user):
    status = get_publishing_status(user["id"])
    if not status["eligible"]:
        _explore(user, can_propose=False)
        return
    explore_tab, mine_tab, proposals_tab = st.tabs(
        ["Explorar", "Mis desafíos", "Mis propuestas"]
    )
    with explore_tab:
        _explore(user, can_propose=status["eligible"])
    with mine_tab:
        _mine(user)
    with proposals_tab:
        _proposals(user)
