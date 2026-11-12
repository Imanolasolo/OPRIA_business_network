"""
Registry of the modules that can appear on the unified user dashboard.

Each module declares when it is visible. Adding role-based modules later only
requires registering a new DashboardModule with its own visibility rule.
"""

from dataclasses import dataclass
from typing import Callable

from modules.dashboard.home import render_home
from modules.members import challenges, events, network, opria_projects, profile, projects, showcase
from modules.organizations.dashboard import render_organization_dashboard


@dataclass(frozen=True)
class DashboardModule:
    key: str
    label: str
    icon: str
    render: Callable[[dict], None]
    is_visible: Callable[[dict], bool] = lambda user: True


DASHBOARD_MODULES = (
    DashboardModule("home", "Inicio", "home", render_home),
    DashboardModule("profile", "Mi perfil", "person", profile.render_profile),
    DashboardModule("network", "Directorio y conexiones", "group", network.render_network),
    DashboardModule("projects", "Oportunidades", "work", projects.render_projects),
    DashboardModule("showcase", "Escaparate", "storefront", showcase.render_showcase),
    DashboardModule("events", "Eventos", "event", events.render_events),
    DashboardModule("challenges", "Desafíos", "emoji_events", challenges.render_challenges),
    DashboardModule(
        "opria_projects", "Proyectos con OPRIA", "handshake",
        opria_projects.render_opria_projects,
    ),
    DashboardModule(
        "organization",
        "Mi organización",
        "apartment",
        render_organization_dashboard,
        is_visible=lambda user: user.get("organization") is not None,
    ),
)


def get_visible_modules(user):
    return [module for module in DASHBOARD_MODULES if module.is_visible(user)]
