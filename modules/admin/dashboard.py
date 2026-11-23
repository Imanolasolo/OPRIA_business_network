import streamlit as st

from modules.components.cards import stat_card
from modules.components.sidebar import render_sidebar_header, render_sidebar_logout
from modules.components.theme import page_header
from translations import t
from modules.admin.showcase import render_admin_showcase
from database_operations.associates import list_pending_associates
from database_operations.challenges import (
    close_challenge,
    confirm_selection_as_opria,
    list_challenge_overview,
    shortlist_proposal,
)
from database_operations.notifications import (
    list_unread_notifications,
    mark_notification_read,
)
from database_operations.opria_projects import (
    confirm_completion_as_opria,
    list_opria_projects_for_admin,
    set_opria_project_status,
)
from modules.members.opria_projects import STATUS_LABELS as PROJECT_STATUS_LABELS
from database_operations.mvp import (
    add_organization_member,
    approve_user,
    delete_user,
    get_publishing_status,
    list_events_for_admin,
    set_publish_permission,
    set_user_plan,
    list_moderation_queue,
    list_organizations,
    list_pending_users,
    list_users_for_admin,
    moderate_item,
    remove_organization_member,
    save_organization,
    set_member_status,
    list_organization_members,
    set_organization_status,
)


def render_admin_dashboard(user):
    if not user.get("admin_roles"):
        st.error("Acceso restringido a administradores OPRIA.")
        return
    render_sidebar_header(user, t("dashboard.administrator"), ", ".join(user["admin_roles"]).title())
    with st.sidebar:
        st.caption("Panel de administración OPRIA. Para ver el panel de usuario necesitas una cuenta de usuario.")
    render_sidebar_logout()

    page_header("admin_panel_settings", "Panel de administración", "Aprobaciones, organizaciones, integrantes, permisos y moderación.")

    pending = len(list_pending_users(user["id"]))
    unread = len(list_unread_notifications(user["id"]))
    queue = len(list_moderation_queue(user["id"]))
    metrics = st.columns(4)
    with metrics[0]:
        stat_card("how_to_reg", "Accesos pendientes", pending)
    with metrics[1]:
        stat_card("notifications", "Avisos sin leer", unread)
    with metrics[2]:
        stat_card("gavel", "Por moderar", queue)
    with metrics[3]:
        stat_card("group", "Cuentas", len(list_users_for_admin(user["id"])))

    (access_tab, org_tab, members_tab, perms_tab, events_tab, challenges_tab,
     projects_tab, showcase_tab, moderation_tab) = st.tabs([
        ":material/how_to_reg: Accesos",
        ":material/apartment: Organizaciones",
        ":material/group: Integrantes",
        ":material/key: Permisos",
        ":material/event: Eventos",
        ":material/emoji_events: Desafíos",
        ":material/handshake: Proyectos",
        ":material/storefront: Escaparate",
        ":material/gavel: Moderación",
    ])

    with showcase_tab:
        render_admin_showcase(user)

    with projects_tab:
        st.subheader("Proyectos solicitados a OPRIA")
        st.caption(
            "Define alcance y presupuesto por WhatsApp. El proyecto se completa cuando "
            "OPRIA y el solicitante lo confirman."
        )
        all_projects = list_opria_projects_for_admin(user["id"])
        status_filter = st.selectbox(
            "Filtrar por estado", ["todos", *PROJECT_STATUS_LABELS],
            format_func=lambda key: "Todos" if key == "todos" else PROJECT_STATUS_LABELS[key],
            key="admin_project_filter",
        )
        shown = [p for p in all_projects if status_filter in ("todos", p["status"])]
        if not shown:
            st.info("No hay proyectos con ese filtro.")
        for project in shown:
            with st.container(border=True):
                st.markdown(f"**{project['title']}** · {project['project_type']}")
                st.caption(
                    f"{project['requester_name']} ({project['requester_email']}) · "
                    f"{project.get('organization_name') or project.get('requester_role') or 'miembro'} · "
                    f"{PROJECT_STATUS_LABELS[project['status']]} · {project['created_at']}"
                )
                st.write(project["description"])
                if project.get("timeline"):
                    st.caption(f"Plazo deseado: {project['timeline']}")
                if project["status"] in ("completed",):
                    st.caption(f"Completado: {project['completed_at']}")
                    continue
                options = ["requested", "in_conversation", "proposal_sent", "in_progress", "discarded"]
                new_status = st.selectbox(
                    "Estado", options, index=options.index(project["status"]),
                    format_func=lambda key: PROJECT_STATUS_LABELS[key],
                    key=f"pstatus_{project['id']}",
                )
                notes = st.text_area(
                    "Notas internas", value=project.get("admin_notes") or "",
                    key=f"pnotes_{project['id']}",
                )
                if st.button("Guardar", key=f"psave_{project['id']}"):
                    set_opria_project_status(user["id"], project["id"], new_status, notes)
                    st.rerun()
                if project["status"] == "in_progress":
                    st.caption(
                        f"Cierre: OPRIA {'confirmó' if project['opria_confirmed_at'] else 'pendiente'} · "
                        f"Solicitante {'confirmó' if project['requester_confirmed_at'] else 'pendiente'}"
                    )
                    if not project["opria_confirmed_at"] and st.button(
                        "Confirmar finalización (OPRIA)", key=f"pconfirm_{project['id']}",
                        type="primary",
                    ):
                        confirm_completion_as_opria(user["id"], project["id"])
                        st.rerun()

    with events_tab:
        st.subheader("Eventos publicados e inscritos")
        events = list_events_for_admin(user["id"])
        if not events:
            st.info("No hay eventos publicados.")
        for event in events:
            registrations = event["registrations"]
            active = [r for r in registrations if r["status"] in ("registered", "attended")]
            with st.container(border=True):
                st.markdown(f"**{event['title']}**")
                st.caption(
                    f"{event.get('organization_name') or event.get('organizer_name') or 'OPRIA'} · "
                    f"{event.get('event_type') or 'Evento'} · visibilidad: {event['visibility']}"
                )
                st.write(event.get("description") or "")
                capacity = event.get("capacity")
                price = "Gratuito" if event["access_type"] == "free" else (
                    f"{event['access_type']} · {event['price']} {event.get('currency') or ''}"
                )
                st.caption(
                    f"Inicio: {event['starts_at']}"
                    + (f" · Fin: {event['ends_at']}" if event.get("ends_at") else "")
                    + f" · Lugar: {event.get('location') or event.get('online_url') or 'Por definir'}"
                    + f" · Acceso: {price}"
                    + f" · Inscritos: {len(active)}" + (f"/{capacity}" if capacity else "")
                )
                with st.expander(f"Inscritos ({len(registrations)})"):
                    if not registrations:
                        st.caption("Nadie se ha inscrito todavía.")
                    else:
                        st.dataframe(
                            [
                                {
                                    "Nombre": r["full_name"],
                                    "Email": r["email"],
                                    "Estado": r["status"],
                                    "Pago": r["payment_status"],
                                    "Inscrito": r["registered_at"],
                                }
                                for r in registrations
                            ],
                            hide_index=True,
                            use_container_width=True,
                        )

    with challenges_tab:
        st.subheader("Desafíos y propuestas")
        st.caption(
            "Preselecciona propuestas para presentarlas al retador. La selección final "
            "requiere tu confirmación y la del retador sobre la misma propuesta."
        )
        overview = list_challenge_overview(user["id"])
        if not overview:
            st.info("No hay desafíos publicados.")
        for challenge in overview:
            with st.container(border=True):
                st.markdown(f"**{challenge['title']}**")
                st.caption(
                    f"{challenge.get('organization_name') or challenge.get('owner_name')} · "
                    f"{challenge['status']}"
                )
                if challenge["status"] == "published" and st.button(
                    "Cerrar desafío", key=f"close_ch_{challenge['id']}"
                ):
                    close_challenge(user["id"], challenge["id"])
                    st.rerun()
                if not challenge["proposals"]:
                    st.caption("Sin propuestas todavía.")
                for proposal in challenge["proposals"]:
                    st.divider()
                    st.markdown(f"**{proposal['proposer_name']}** · {proposal['proposer_email']}")
                    st.write(proposal["summary"])
                    if proposal["details"]:
                        st.caption(proposal["details"])
                    st.caption(
                        f"Estado: {proposal['status']} · "
                        f"OPRIA: {'confirmó' if proposal['opria_confirmed_at'] else 'pendiente'} · "
                        f"Retador: {'confirmó' if proposal['challenger_confirmed_at'] else 'pendiente'}"
                    )
                    if challenge["status"] != "published":
                        continue
                    cols = st.columns(3)
                    if proposal["status"] == "submitted":
                        if cols[0].button("Preseleccionar y presentar", key=f"short_{proposal['id']}"):
                            shortlist_proposal(user["id"], proposal["id"], True)
                            st.rerun()
                    elif proposal["status"] == "shortlisted":
                        if not proposal["opria_confirmed_at"] and cols[0].button(
                            "Confirmar selección (OPRIA)", key=f"opria_ok_{proposal['id']}",
                            type="primary",
                        ):
                            confirm_selection_as_opria(user["id"], proposal["id"])
                            st.rerun()
                        if cols[1].button("Quitar de la preselección", key=f"unshort_{proposal['id']}"):
                            shortlist_proposal(user["id"], proposal["id"], False)
                            st.rerun()

    with perms_tab:
        st.subheader("Permisos de publicación y planes")
        st.caption(
            "Individual Member solo consulta. Business Partner y Organization "
            "publican solo si les concedes permiso tras hablar por WhatsApp."
        )
        plans = ["base", "business", "executive"]
        for account in list_users_for_admin(user["id"]):
            if account["is_admin"] or account["status"] != "active":
                continue
            status = get_publishing_status(account["id"])
            with st.container(border=True):
                st.markdown(f"**{account['full_name']}** · {account['email']}")
                st.caption(
                    f"Tipo: {account['registration_type'] or 'n/d'} · "
                    f"Plan: {status['plan'] or 'sin plan'}"
                )
                plan_col, pub_col = st.columns(2)
                current = status["plan"] if status["plan"] in plans else "base"
                new_plan = plan_col.selectbox(
                    "Plan (contenido de pago)", plans, index=plans.index(current),
                    key=f"plan_{account['id']}",
                )
                if new_plan != current and plan_col.button(
                    "Aplicar plan", key=f"apply_plan_{account['id']}"
                ):
                    set_user_plan(account["id"], new_plan, user["id"])
                    st.rerun()
                if not status["eligible"]:
                    pub_col.info("Solo consulta contenido.")
                elif status["granted"]:
                    pub_col.success("Puede publicar")
                    if pub_col.button("Retirar permiso", key=f"revoke_pub_{account['id']}"):
                        set_publish_permission(account["id"], False, user["id"])
                        st.rerun()
                else:
                    pub_col.warning("Sin permiso de publicar")
                    if pub_col.button("Conceder permiso", key=f"grant_pub_{account['id']}"):
                        set_publish_permission(account["id"], True, user["id"])
                        st.rerun()

    with access_tab:
        notifications = list_unread_notifications(user["id"])
        for notification in notifications:
            with st.container(border=True):
                st.markdown(f"🔔 **{notification['title']}**")
                st.write(notification["message"])
                st.caption(notification["created_at"])
                if st.button("Marcar como leída", key=f"read_notification_{notification['id']}"):
                    mark_notification_read(user["id"], notification["id"])
                    st.rerun()
        st.subheader("Solicitudes de acceso")
        pending = list_pending_users(user["id"])
        associate_orgs = list_pending_associates(user["id"])
        if not pending:
            st.info("No hay accesos pendientes.")
        for applicant in pending:
            with st.container(border=True):
                st.markdown(f"**{applicant['full_name']}** · {applicant['email']}")
                if applicant["id"] in associate_orgs:
                    st.caption(
                        f"Asociado de {associate_orgs[applicant['id']]}"
                        f" · {applicant['created_at']}"
                    )
                else:
                    st.caption(
                        f"Membresía solicitada: {applicant.get('requested_plan') or '—'}"
                        f" · {applicant['created_at']}"
                    )
                approve_col, reject_col = st.columns(2)
                if approve_col.button(
                    "Aprobar acceso", key=f"approve_user_{applicant['id']}",
                ):
                    try:
                        approve_user(user["id"], applicant["id"], True)
                        st.success("Cuenta aprobada.")
                        st.rerun()
                    except ValueError as error:
                        st.warning(str(error))
                if reject_col.button("Rechazar", key=f"reject_user_{applicant['id']}"):
                    approve_user(user["id"], applicant["id"], False)
                    st.rerun()

    with org_tab:
        st.subheader("Organizaciones")
        organizations = list_organizations(user["id"])
        for organization in organizations:
            st.write(
                f"**{organization['name']}** · {organization['organization_type']} · "
                f"{organization['status']} · integrantes activos: {organization['member_count']}"
            )
        if organizations:
            organization_by_label = {
                f"{item['name']} · {item['id']}": item for item in organizations
            }
            selected_label = st.selectbox(
                "Editar estado o datos", list(organization_by_label),
                key="admin_edit_org_selection",
            )
            selected_org = organization_by_label[selected_label]
            with st.form("admin_edit_organization"):
                edit_name = st.text_input("Nombre", value=selected_org["name"])
                organization_types = [
                    "company", "chamber", "university", "association", "institution", "other"
                ]
                edit_type = st.selectbox(
                    "Tipo", organization_types,
                    index=organization_types.index(selected_org["organization_type"]),
                )
                edit_description = st.text_area(
                    "Descripción", value=selected_org.get("description") or ""
                )
                edit_website = st.text_input(
                    "Sitio web", value=selected_org.get("website") or ""
                )
                edit_country = st.text_input(
                    "País", value=selected_org.get("country") or ""
                )
                edit_city = st.text_input("Ciudad", value=selected_org.get("city") or "")
                if st.form_submit_button("Guardar cambios"):
                    try:
                        save_organization({
                            "name": edit_name, "organization_type": edit_type,
                            "description": edit_description, "website": edit_website,
                            "country": edit_country, "city": edit_city,
                        }, organization_id=selected_org["id"], admin_id=user["id"])
                        st.success("Organización actualizada.")
                        st.rerun()
                    except ValueError as error:
                        st.warning(str(error))
            status_col1, status_col2 = st.columns(2)
            if selected_org["status"] == "active":
                if status_col1.button(
                    "Suspender organización", key=f"suspend_org_{selected_org['id']}"
                ):
                    set_organization_status(
                        selected_org["id"], "suspended", user["id"]
                    )
                    st.rerun()
            elif selected_org["status"] == "suspended":
                if status_col1.button(
                    "Reactivar organización", key=f"activate_org_{selected_org['id']}"
                ):
                    set_organization_status(selected_org["id"], "active", user["id"])
                    st.rerun()
            if status_col2.button(
                "Rechazar organización", key=f"reject_org_{selected_org['id']}"
            ):
                set_organization_status(selected_org["id"], "rejected", user["id"])
                st.rerun()
        with st.expander("Crear organización"):
            with st.form("admin_create_organization"):
                name = st.text_input("Nombre")
                org_type = st.selectbox(
                    "Tipo", ["company", "chamber", "university", "association", "institution", "other"]
                )
                description = st.text_area("Descripción")
                website = st.text_input("Sitio web")
                country = st.text_input("País")
                city = st.text_input("Ciudad")
                if st.form_submit_button("Crear"):
                    try:
                        save_organization({
                            "name": name, "organization_type": org_type,
                            "description": description, "website": website,
                            "country": country, "city": city,
                        }, admin_id=user["id"])
                        st.success("Organización creada.")
                        st.rerun()
                    except ValueError as error:
                        st.warning(str(error))

    with members_tab:
        st.subheader("Gestión de integrantes")
        organizations = list_organizations(user["id"])
        users = list_users_for_admin(user["id"])
        active_users = [item for item in users if item["status"] == "active"]
        active_orgs = [item for item in organizations if item["status"] == "active"]
        if active_orgs and active_users:
            org_by_label = {f"{o['name']} · {o['id']}": o for o in active_orgs}
            user_by_label = {f"{u['full_name']} · {u['email']}": u for u in active_users}
            with st.form("assign_org_member"):
                org_label = st.selectbox("Organización", list(org_by_label))
                user_label = st.selectbox("Integrante activo", list(user_by_label))
                role = st.selectbox("Rol", ["member", "manager", "admin", "owner"])
                if st.form_submit_button("Asignar integrante"):
                    try:
                        add_organization_member(
                            user_by_label[user_label]["id"],
                            org_by_label[org_label]["id"],
                            role,
                            admin_id=user["id"],
                        )
                        st.success("Integrante asignado.")
                        st.rerun()
                    except ValueError as error:
                        st.warning(str(error))
            selected_org_label = st.selectbox(
                "Ver integrantes", list(org_by_label), key="org_members_selector"
            )
            selected_org = org_by_label[selected_org_label]
            for member in list_organization_members(selected_org["id"], user["id"]):
                left, right = st.columns([4, 1])
                left.write(
                    f"{member['full_name']} · {member['email']} · "
                    f"{member['organization_role']} · {member['status']}"
                )
                if right.button("Quitar", key=f"remove_org_member_{member['id']}"):
                    remove_organization_member(
                        selected_org["id"], member["user_id"], admin_id=user["id"]
                    )
                    st.rerun()
        else:
            st.info("Se requieren organizaciones y cuentas activas para asignar integrantes.")
        st.divider()
        st.subheader("Cuentas")
        pending_delete = st.session_state.get("admin_delete_user_id")
        for account in users:
            left, middle, right = st.columns([5, 1, 1])
            left.write(
                f"{account['full_name']} · {account['email']} · "
                f"{account['status']}"
            )
            if account["status"] == "active" and middle.button(
                "Suspender", key=f"suspend_{account['id']}"
            ):
                set_member_status(account["id"], "suspended", admin_id=user["id"])
                st.rerun()
            elif account["status"] == "suspended" and middle.button(
                "Reactivar", key=f"reactivate_{account['id']}"
            ):
                set_member_status(account["id"], "active", admin_id=user["id"])
                st.rerun()
            can_delete = not account["is_admin"] and account["id"] != user["id"]
            if can_delete and right.button("Eliminar", key=f"delete_{account['id']}"):
                st.session_state["admin_delete_user_id"] = account["id"]
                st.rerun()
            if pending_delete == account["id"]:
                with st.container(border=True):
                    st.warning(
                        f"Vas a eliminar definitivamente a **{account['full_name']}** "
                        f"({account['email']}) y sus datos asociados. "
                        "Esta acción no se puede deshacer."
                    )
                    reason = st.text_input(
                        "Motivo (opcional)", key=f"delete_reason_{account['id']}"
                    )
                    confirm_col, cancel_col = st.columns(2)
                    if confirm_col.button(
                        "Confirmar eliminación", type="primary",
                        key=f"confirm_delete_{account['id']}",
                    ):
                        try:
                            delete_user(account["id"], admin_id=user["id"], reason=reason)
                            st.session_state.pop("admin_delete_user_id", None)
                            st.rerun()
                        except ValueError as error:
                            st.error(str(error))
                    if cancel_col.button("Cancelar", key=f"cancel_delete_{account['id']}"):
                        st.session_state.pop("admin_delete_user_id", None)
                        st.rerun()

    with moderation_tab:
        st.subheader("Publicaciones pendientes")
        queue = list_moderation_queue(user["id"])
        if not queue:
            st.info("No hay oportunidades, eventos ni desafíos pendientes de moderación.")
        for item in queue:
            with st.container(border=True):
                st.markdown(f"**{item['kind'].title()}: {item['title']}**")
                st.caption(f"Visibilidad propuesta: {item['visibility']} · {item['created_at']}")
                st.write(item["description"])
                approve_col, reject_col = st.columns(2)
                if approve_col.button("Publicar", key=f"publish_{item['kind']}_{item['id']}"):
                    moderate_item(user["id"], item["kind"], item["id"], True)
                    st.rerun()
                if reject_col.button("Rechazar", key=f"moderate_reject_{item['kind']}_{item['id']}"):
                    moderate_item(user["id"], item["kind"], item["id"], False)
                    st.rerun()