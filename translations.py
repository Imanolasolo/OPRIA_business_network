"""Interface translations for OPRIA Business Network.

Translation keys are stable identifiers, independent of the displayed text.
User-generated content and downloadable documents are not translated here.
"""

DEFAULT_LANGUAGE = "es"
LANGUAGES = ("es", "en")

TRANSLATIONS = {
    "es": {
        "navigation.login": "Iniciar sesión",
        "navigation.join": "Únete",
        "navigation.back": "Volver",
        "navigation.logout": "Cerrar sesión",
        "auth.login.title": "Bienvenido <span>de vuelta</span>",
        "auth.login.subtitle": "Accede a tu panel de OPRIA Business Network.",
        "auth.register.title": "Únete a la <span>red</span>",
        "auth.register.subtitle": (
            "Conecta con empresas, profesionales e instituciones."
        ),
        "navigation.language": "Idioma",
        "landing.hero.title": "Conexiones, oportunidades y <span>negocios</span>",
        "landing.hero.subtitle": (
            "Aquí los negocios empiezan con las personas adecuadas. Descubre oportunidades, "
            "resuelve desafíos reales y construye alianzas de confianza con profesionales y "
            "organizaciones que comparten tu ambición, con el respaldo y la asesoría cercana de OPRIA."
        ),
        "landing.topics": "Qué puedes hacer en la plataforma",
        "landing.roles": "Elige cómo quieres participar",
        "landing.showcase": "Escaparate",
        "landing.privacy": (
            ":material/lock: Los perfiles y datos de contacto tienen controles de privacidad; "
            "las publicaciones se revisan antes de su difusión."
        ),
        "landing.video": "Conoce OPRIA en español",
        "landing.video.english": "Conoce OPRIA en inglés",
        "landing.download": "Descargar PDF de {title}",
        "landing.pdf_error": "No se pudo cargar el PDF de {title}. Inténtalo más tarde.",
        "showcase.intro": "**Ideas, conocimientos y soluciones creadas por OPRIA.**\n\nDescubre webinars, ebooks, aplicaciones y servicios, gratuitos o de pago.",
        "showcase.caption": "Estas ofertas son públicas. El acceso y los pagos se coordinan con el responsable de cada oferta; no se procesan en la plataforma.",
        "showcase.empty": "Aún no hay ofertas públicas en el Escaparate.",
        "showcase.free": "Gratis",
        "showcase.access": "Más información o acceso",
        "auth.email": "Correo electrónico",
        "auth.password": "Contraseña",
        "auth.signin": "Iniciar sesión",
        "auth.create": "Crear cuenta",
        "auth.back_home": "Volver al inicio",
        "auth.already": "¿Ya tienes cuenta? Inicia sesión",
        "auth.type": "Tipo de registro",
        "auth.individual": "Miembro individual",
        "auth.business": "Socio de negocios",
        "auth.organization": "Organización",
        "auth.individual_info": "Solicita una membresía individual Base.",
        "auth.business_info": "Solicita una membresía individual Business Partner.",
        "auth.organization_info": "Registra una empresa o institución. El estatus de organización fundadora requiere una aprobación independiente.",
        "auth.full_name": "Nombre completo",
        "auth.organization_name": "Nombre de la organización",
        "auth.organization_type": "Tipo de organización",
        "auth.company": "Empresa",
        "auth.chamber": "Cámara",
        "auth.university": "Universidad",
        "auth.association": "Asociación",
        "auth.institution": "Institución",
        "auth.other": "Otra",
        "auth.confirm": "Confirmar contraseña",
        "auth.terms": "Acepto los términos de registro y la política de privacidad.",
        "auth.terms_required": "Debes aceptar los términos para continuar.",
        "auth.pending": "Tu cuenta está pendiente de aprobación. Para que OPRIA la acepte, escríbenos por WhatsApp.",
        "auth.last_step": "Último paso: envía tu solicitud a OPRIA por WhatsApp para que la acepten.",
        "auth.whatsapp": "Solicitar aceptación por WhatsApp",
        "auth.blocked": "Demasiados intentos fallidos en esta sesión. Inténtalo más tarde.",
        "auth.suspended": "Tu cuenta ha sido suspendida. Contacta con el soporte de OPRIA.",
        "auth.rejected": "Tu registro fue rechazado. Contacta con el soporte de OPRIA.",
        "auth.login_error": "No se pudo completar el inicio de sesión. Inténtalo de nuevo.",
        "auth.invalid_credentials": "Correo electrónico o contraseña incorrectos.",
        "auth.authenticate_error": "No se pudo autenticar. Inténtalo de nuevo.",
        "auth.enter_password": "Introduce una contraseña.",
        "auth.short_password": "La contraseña debe tener al menos {length} caracteres.",
        "auth.long_password": "La contraseña no puede superar los 72 bytes UTF-8.",
        "auth.password_mismatch": "Las contraseñas no coinciden.",
        "auth.enter_name": "Introduce tu nombre completo.",
        "auth.invalid_email": "Introduce un correo electrónico válido.",
        "auth.invalid_registration": "Tipo de registro no válido.",
        "auth.enter_organization": "Introduce el nombre de la organización.",
        "auth.invalid_organization": "Tipo de organización no válido.",
        "auth.duplicate": "Ya existe una cuenta con este correo electrónico.",
        "auth.plan_unavailable": "El plan de membresía solicitado no está disponible.",
        "auth.business_plan_unavailable": "El plan Business para organizaciones no está disponible.",
        "auth.registration_error": "No se pudo completar el registro.",
        "auth.database_error": "Se produjo un error de base de datos durante el registro.",
        "auth.registration_success": "Registro enviado. OPRIA revisará tu cuenta antes de activar el acceso.",
        "dashboard.modules": "Módulos",
        "dashboard.home": "Inicio",
        "dashboard.profile": "Mi perfil",
        "dashboard.network": "Directorio y conexiones",
        "dashboard.projects": "Oportunidades",
        "dashboard.showcase": "Escaparate",
        "dashboard.events": "Eventos",
        "dashboard.challenges": "Desafíos",
        "dashboard.opria_projects": "Proyectos con OPRIA",
        "dashboard.organization": "Mi organización",
        "dashboard.associates": "Asociados (CRM)",
        "dashboard.marketplace": "Marketplace",
        "dashboard.promotions": "Promociones y ofertas",
        "dashboard.institutional_associate": "Asociado institucional",
        "dashboard.member": "Miembro",
        "dashboard.administrator": "Administrador",
    },
    "en": {
        "navigation.login": "Log in",
        "navigation.join": "Join us",
        "navigation.back": "Back",
        "navigation.logout": "Log out",
        "auth.login.title": "Welcome <span>back</span>",
        "auth.login.subtitle": "Access your OPRIA Business Network dashboard.",
        "auth.register.title": "Join the <span>network</span>",
        "auth.register.subtitle": (
            "Connect with companies, professionals and institutions."
        ),
        "navigation.language": "Language",
        "landing.hero.title": "Connections, opportunities and <span>business</span>",
        "landing.hero.subtitle": (
            "Business starts with the right people. Discover opportunities, solve real "
            "challenges and build trusted partnerships with professionals and organizations "
            "who share your ambition, supported by OPRIA's hands-on guidance."
        ),
        "landing.topics": "What you can do on the platform",
        "landing.roles": "Choose how you want to participate",
        "landing.showcase": "Showcase",
        "landing.privacy": ":material/lock: Profiles and contact details have privacy controls; posts are reviewed before publication.",
        "landing.video": "Discover OPRIA in Spanish",
        "landing.video.english": "Discover OPRIA in English",
        "landing.download": "Download {title} PDF",
        "landing.pdf_error": "Could not load the PDF for {title}. Please try again later.",
        "showcase.intro": "**Ideas, knowledge and solutions created by OPRIA.**\n\nDiscover webinars, ebooks, applications and services, free or paid.",
        "showcase.caption": "These offers are public. Access and payment are arranged with each offer's provider; they are not processed on the platform.",
        "showcase.empty": "There are no public offers in the showcase yet.",
        "showcase.free": "Free",
        "showcase.access": "More information or access",
        "auth.email": "Email address",
        "auth.password": "Password",
        "auth.signin": "Sign in",
        "auth.create": "Create an account",
        "auth.back_home": "Back to home",
        "auth.already": "Already registered? Sign in",
        "auth.type": "Registration type",
        "auth.individual": "Individual Member",
        "auth.business": "Business Partner",
        "auth.organization": "Organization",
        "auth.individual_info": "Apply for an individual Base membership.",
        "auth.business_info": "Apply for an individual Business Partner membership.",
        "auth.organization_info": "Register a company or institution. Founding Organization status requires separate approval.",
        "auth.full_name": "Full name",
        "auth.organization_name": "Organization name",
        "auth.organization_type": "Organization type",
        "auth.company": "Company",
        "auth.chamber": "Chamber",
        "auth.university": "University",
        "auth.association": "Association",
        "auth.institution": "Institution",
        "auth.other": "Other",
        "auth.confirm": "Confirm password",
        "auth.terms": "I accept the registration terms and privacy policy.",
        "auth.terms_required": "You must accept the terms to continue.",
        "auth.pending": "Your account is pending approval. Contact OPRIA on WhatsApp to request acceptance.",
        "auth.last_step": "Last step: send your request to OPRIA on WhatsApp for acceptance.",
        "auth.whatsapp": "Request acceptance on WhatsApp",
        "auth.blocked": "Too many unsuccessful attempts in this session. Please try again later.",
        "auth.suspended": "Your account has been suspended. Contact OPRIA support.",
        "auth.rejected": "Your registration was rejected. Contact OPRIA support.",
        "auth.login_error": "Unable to complete login. Please try again.",
        "auth.invalid_credentials": "Invalid email or password.",
        "auth.authenticate_error": "Unable to authenticate. Please try again.",
        "auth.enter_password": "Enter a password.",
        "auth.short_password": "Password must contain at least {length} characters.",
        "auth.long_password": "Password cannot exceed 72 UTF-8 bytes.",
        "auth.password_mismatch": "Passwords do not match.",
        "auth.enter_name": "Enter your full name.",
        "auth.invalid_email": "Enter a valid email address.",
        "auth.invalid_registration": "Invalid registration type.",
        "auth.enter_organization": "Enter the organization name.",
        "auth.invalid_organization": "Invalid organization type.",
        "auth.duplicate": "An account with this email already exists.",
        "auth.plan_unavailable": "The requested membership plan is unavailable.",
        "auth.business_plan_unavailable": "Business organization plan is unavailable.",
        "auth.registration_error": "Registration could not be completed.",
        "auth.database_error": "A database error occurred during registration.",
        "auth.registration_success": "Registration submitted. OPRIA will review your account before access is activated.",
        "dashboard.modules": "Modules",
        "dashboard.home": "Home",
        "dashboard.profile": "My profile",
        "dashboard.network": "Directory and connections",
        "dashboard.projects": "Opportunities",
        "dashboard.showcase": "Showcase",
        "dashboard.events": "Events",
        "dashboard.challenges": "Challenges",
        "dashboard.opria_projects": "Projects with OPRIA",
        "dashboard.organization": "My organization",
        "dashboard.associates": "Associates (CRM)",
        "dashboard.marketplace": "Marketplace",
        "dashboard.promotions": "Promotions and offers",
        "dashboard.institutional_associate": "Institutional associate",
        "dashboard.member": "Member",
        "dashboard.administrator": "Administrator",
    },
}

UI_TEXT = {
    "home.greeting": ("Hola, {name}", "Hello, {name}"),
    "home.subtitle": ("Resumen de tu actividad en OPRIA Business Network.", "An overview of your OPRIA Business Network activity."),
    "home.membership": ("Membresía", "Membership"),
    "home.pending": ("Pendiente", "Pending"),
    "home.members": ("Miembros", "Members"),
    "home.latest_opportunities": ("Últimas oportunidades", "Latest opportunities"),
    "home.no_opportunities": ("Aún no hay oportunidades para tu nivel de acceso.", "There are no opportunities available for your access level yet."),
    "home.upcoming_events": ("Próximos eventos", "Upcoming events"),
    "home.no_events": ("No hay eventos publicados.", "There are no published events."),
    "home.access": ("Tu acceso · {role}", "Your access · {role}"),
    "home.read_only": ("Puedes **consultar** contenido de la red. El contenido de pago se habilita tras coordinarlo con OPRIA por WhatsApp.", "You can **browse** network content. Paid content is enabled after coordinating with OPRIA on WhatsApp."),
    "home.can_publish": ("Puedes **consultar y publicar** contenido. Tus publicaciones pasan por revisión de OPRIA.", "You can **browse and publish** content. Your posts are reviewed by OPRIA."),
    "home.need_permission": ("Puedes **consultar** contenido. Para **publicar** necesitas el permiso de OPRIA, que se coordina por WhatsApp.", "You can **browse** content. To **publish**, you need OPRIA's permission, arranged on WhatsApp."),
    "home.request_paid": ("Pedir contenido de pago", "Request paid content"),
    "home.request_publish": ("Pedir permiso para publicar", "Request publishing permission"),
    "home.quick": ("Accesos rápidos", "Quick links"),
    "home.complete_profile": ("Completar mi perfil", "Complete my profile"),
    "home.explore": ("Explorar el directorio", "Explore the directory"),
    "home.view_opportunities": ("Ver oportunidades", "View opportunities"),
    "home.view_events": ("Ver eventos", "View events"),
    "profile.title": ("Mi perfil y privacidad", "My profile and privacy"),
    "profile.job": ("Cargo", "Job title"),
    "profile.bio": ("Presentación", "Biography"),
    "profile.country": ("País", "Country"),
    "profile.city": ("Ciudad", "City"),
    "profile.sectors": ("Sectores (separados por coma)", "Sectors (comma-separated)"),
    "profile.specialties": ("Especialidades", "Specialties"),
    "profile.capabilities": ("Capacidades", "Capabilities"),
    "profile.interests": ("Intereses de colaboración", "Collaboration interests"),
    "profile.website": ("Sitio web", "Website"),
    "profile.directory": ("Permitir que mi perfil aparezca en el directorio", "Allow my profile to appear in the directory"),
    "profile.contact": ("Permitir que mi correo, sitio web y LinkedIn se compartan con conexiones aceptadas", "Allow my email, website and LinkedIn to be shared with accepted connections"),
    "profile.save": ("Guardar perfil", "Save profile"),
    "profile.saved": ("Perfil actualizado.", "Profile updated."),
    "network.title": ("Directorio de miembros", "Member directory"),
    "network.search": ("Buscar por nombre, cargo, ubicación o sector", "Search by name, job title, location or sector"),
    "network.empty": ("No hay perfiles visibles que coincidan con la búsqueda.", "No visible profiles match your search."),
    "network.sectors": ("Sectores", "Sectors"),
    "network.accepted": ("Conexión aceptada", "Connection accepted"),
    "network.shared": ("Contacto compartido", "Shared contact"),
    "network.message": ("Mensaje (opcional)", "Message (optional)"),
    "network.request": ("Solicitar conexión", "Request connection"),
    "network.sent": ("Solicitud enviada.", "Request sent."),
    "network.connections": ("Solicitudes y conexiones", "Requests and connections"),
    "network.accept": ("Aceptar", "Accept"),
    "network.reject": ("Rechazar", "Reject"),
    "opportunity.caption": ("Solo se muestran publicaciones aprobadas y accesibles para tu membresía.", "Only approved posts available to your membership are shown."),
    "opportunity.required": ("Capacidades requeridas", "Required capabilities"),
    "opportunity.propose": ("Proponer una oportunidad", "Propose an opportunity"),
    "opportunity.category": ("Categoría", "Category"),
    "opportunity.sent": ("Enviada a moderación OPRIA; aún no será visible.", "Sent to OPRIA for moderation; it will not be visible yet."),
    "common.title": ("Título", "Title"),
    "common.description": ("Descripción", "Description"),
    "common.visibility": ("Visibilidad", "Visibility"),
    "common.review": ("Enviar a revisión", "Submit for review"),
    "events.empty": ("No hay eventos publicados disponibles para tu acceso.", "No published events are available at your access level."),
    "events.register": ("Inscribirme", "Register"),
    "events.registered": ("Solicitud registrada.", "Registration recorded."),
    "events.waiting": ("Aforo completo; quedaste en lista de espera.", "The event is full; you have been added to the waiting list."),
    "events.acceptance": ("Para que OPRIA acepte tu inscripción, envíale la solicitud por WhatsApp.", "Send your registration request to OPRIA on WhatsApp for acceptance."),
    "events.propose": ("Proponer un evento", "Propose an event"),
    "events.name": ("Nombre del evento", "Event name"),
    "events.start": ("Inicio (ISO, por ejemplo 2026-12-01 09:00)", "Start (ISO, for example 2026-12-01 09:00)"),
    "events.end": ("Fin (opcional)", "End (optional)"),
    "events.location": ("Ubicación o modalidad", "Location or format"),
    "events.sent": ("Evento enviado a moderación OPRIA.", "Event submitted to OPRIA for moderation."),
    "publish.permission": ("Para publicar necesitas el permiso de OPRIA. Lo coordinamos por WhatsApp.", "You need OPRIA's permission to publish. We coordinate this on WhatsApp."),
    "publish.request": ("Solicitar permiso para publicar", "Request publishing permission"),
    "publish.read_only": ("Tu tipo de cuenta es de consulta. Si quieres acceder a contenido de pago, lo coordinamos por WhatsApp.", "Your account is read-only. If you want access to paid content, we coordinate it on WhatsApp."),
    "publish.paid": ("Solicitar acceso a contenido de pago", "Request access to paid content"),
    "publish.sent": ("Solicitud enviada al admin. Continúa la conversación por WhatsApp.", "Request sent to the administrator. Continue the conversation on WhatsApp."),
    "publish.open": ("Abrir WhatsApp", "Open WhatsApp"),
}
for key, (spanish, english) in UI_TEXT.items():
    TRANSLATIONS["es"][key] = spanish
    TRANSLATIONS["en"][key] = english


def translate(language, key):
    """Return a translation, raising an error for an unknown language or key."""
    return TRANSLATIONS[language][key]


def t(key, **values):
    """Translate using the current Streamlit session."""
    import streamlit as st

    return translate(st.session_state.get("language", DEFAULT_LANGUAGE), key).format(**values)


def set_language(language):
    import streamlit as st

    if language not in LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")
    st.session_state["language"] = language


def render_language_buttons(key_prefix):
    import streamlit as st

    language = st.session_state.get("language", DEFAULT_LANGUAGE)
    es, en = st.columns(2)
    for column, code, label in ((es, "es", "ES"), (en, "en", "EN")):
        with column:
            st.button(
                label,
                key=f"{key_prefix}_language_{code}",
                type="primary" if language == code else "secondary",
                use_container_width=True,
                on_click=set_language,
                args=(code,),
                help=t("navigation.language"),
            )
