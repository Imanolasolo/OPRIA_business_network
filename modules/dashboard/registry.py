"""
Registry of the modules that can appear on the unified user dashboard.

Each module declares when it is visible. Adding role-based modules later only
requires registering a new DashboardModule with its own visibility rule.
"""

from dataclasses import dataclass
from typing import Callable

from modules.dashboard.home import render_home
from modules.members import (
    associate, challenges, events, network, opria_projects, profile, projects, showcase,
)
from modules.organizations.associates import can_manage_associates, render_associates
from modules.organizations.dashboard import render_organization_dashboard


@dataclass(frozen=True)
class DashboardModule:
    key: str
    label: str
    icon: str
    render: Callable[[dict], None]
    is_visible: Callable[[dict], bool] = lambda user: True


def _is_associate(user):
    return user.get("associate") is not None


def _is_member(user):
    return not _is_associate(user)


DASHBOARD_MODULES = (
    DashboardModule(
        "associate_home", "Inicio", "home", associate.render_associate_home,
        is_visible=_is_associate,
    ),
    DashboardModule(
        "associate_projects", "Oportunidades", "work",
        associate.render_associate_opportunities, is_visible=_is_associate,
    ),
    DashboardModule(
        "associate_challenges", "Desafíos", "emoji_events",
        associate.render_associate_challenges, is_visible=_is_associate,
    ),
    DashboardModule(
        "associate_marketplace", "Marketplace", "shopping_bag",
        associate.render_associate_marketplace, is_visible=_is_associate,
    ),
    DashboardModule(
        "associate_promotions", "Promociones y ofertas", "sell",
        associate.render_associate_promotions, is_visible=_is_associate,
    ),
    DashboardModule("home", "Inicio", "home", render_home, is_visible=_is_member),
    DashboardModule("profile", "Mi perfil", "person", profile.render_profile, is_visible=_is_member),
    DashboardModule(
        "network", "Directorio y conexiones", "group", network.render_network,
        is_visible=_is_member,
    ),
    DashboardModule("projects", "Oportunidades", "work", projects.render_projects, is_visible=_is_member),
    DashboardModule(
        "showcase", "Escaparate", "storefront", showcase.render_showcase,
        is_visible=_is_member,
    ),
    DashboardModule("events", "Eventos", "event", events.render_events, is_visible=_is_member),
    DashboardModule(
        "challenges", "Desafíos", "emoji_events", challenges.render_challenges,
        is_visible=_is_member,
    ),
    DashboardModule(
        "opria_projects", "Proyectos con OPRIA", "handshake",
        opria_projects.render_opria_projects, is_visible=_is_member,
    ),
    DashboardModule(
        "organization",
        "Mi organización",
        "apartment",
        render_organization_dashboard,
        is_visible=lambda user: _is_member(user) and user.get("organization") is not None,
    ),
    DashboardModule(
        "associates",
        "Asociados (CRM)",
        "contacts",
        render_associates,
        is_visible=lambda user: _is_member(user) and can_manage_associates(user),
    ),
)


def get_visible_modules(user):
    return [module for module in DASHBOARD_MODULES if module.is_visible(user)]
