import logging
from pathlib import Path

import streamlit as st

from modules.components.theme import render_hero
from modules.components.showcase import render_showcase
from translations import DEFAULT_LANGUAGE, t

logger = logging.getLogger(__name__)
PDFS_DIR = Path(__file__).resolve().parents[2] / "pdfs"

ROLES = (
    ("person", "Individual Member",
     "**Tu próximo contacto puede abrirte nuevas perspectivas.**\n\n"
     "Descubre personas, ideas y oportunidades que conectan con tus intereses profesionales.\n\n"
     "- Explora la red y solicita conexiones a tu ritmo.\n"
     "- Consulta oportunidades, desafíos y eventos disponibles para tu membresía.\n"
     "- Comparte tus datos de contacto cuando tú decidas.\n\n"
     "El acceso a contenido de pago se coordina con OPRIA.",
     "Individual_Member_OPRIA_business_network.pdf"),
    ("handshake", "Business Partner",
     "**Haz que tus capacidades encuentren nuevas oportunidades.**\n\n"
     "Como socio de negocio, conecta con profesionales y organizaciones que buscan "
     "colaborar, compartir ideas y afrontar desafíos.\n\n"
     "- Descubre oportunidades y presenta propuestas a desafíos disponibles.\n"
     "- Amplía tu red con conexiones de interés para tu negocio.\n"
     "- Con permiso de OPRIA, publica oportunidades y eventos para dar a conocer "
     "tus iniciativas.",
     "Business_Partner_OPRIA_business_network.pdf"),
    ("apartment", "Organization",
     "**Lleva las ambiciones de tu organización más lejos, en compañía.**\n\n"
     "Encuentra conexiones y capacidades que pueden ayudar a tu equipo a explorar "
     "nuevas posibilidades de negocio.\n\n"
     "- Representa a tu organización y gestiona a tu equipo según tus permisos.\n"
     "- Descubre oportunidades y presenta propuestas a desafíos disponibles.\n"
     "- Con permiso de OPRIA, comparte oportunidades, desafíos y eventos de tu organización.",
     "Organization_OPRIA_business_network.pdf"),
)

TOPICS = (
    ("work", "Oportunidades",
     "Un espacio para encontrar y ofrecer negocio dentro de la red.\n\n"
     "- Publica **oportunidades** de colaboración, alianzas, servicios o inversión.\n"
     "- Indica las **capacidades** que buscas y a quién va dirigida.\n"
     "- Tú decides la **visibilidad**: pública, solo miembros, socios o ejecutiva.\n"
     "- OPRIA **revisa** cada publicación antes de difundirla, para mantener la calidad de la red.",
     "Oportunidades_OPRIA_business_network.pdf"),
    ("emoji_events", "Desafíos",
     "Problemas reales de negocio que la comunidad ayuda a resolver.\n\n"
     "- Una organización o socio plantea un **desafío** concreto: qué necesita y para cuándo.\n"
     "- Miembros y organizaciones con la capacidad adecuada pueden **proponer soluciones**.\n"
     "- OPRIA modera y acompaña el proceso para que las propuestas lleguen a quien corresponde.",
     "Desafíos_OPRIA_business_network.pdf"),
    ("diversity_3", "Relaciones",
     "Conexiones profesionales con criterio, no un directorio masivo.\n\n"
     "- Explora el **directorio** por sector, especialidad o país.\n"
     "- **Solicita conexión** y comparte tus datos de contacto solo cuando tú quieras.\n"
     "- Participa en **eventos y webinars** para conocer a otros miembros.\n"
     "- La orientación es **personal**: hablamos contigo por WhatsApp para entender qué necesitas.",
     "Relaciones_OPRIA_business_network.pdf"),
    ("rocket_launch", "Proyectos con OPRIA",
     "Trabaja junto al equipo OPRIA para llevar una idea a la práctica.\n\n"
     "- **Asesoría** de negocio para definir el alcance, los socios y los siguientes pasos.\n"
     "- Acceso a **contenido y servicios** de la red, gratuitos o de pago según tu membresía.\n"
     "- Acompañamiento para convertir una oportunidad o un desafío en un **proyecto conjunto**.\n"
     "- Todo se coordina directamente con OPRIA, tras una primera conversación por WhatsApp.",
     "Proyectos_con_OPRIA_OPRIA_business_network.pdf"),
)

ENGLISH_TOPICS = {
    "work": (
        "Opportunities",
        "A place to find and offer business opportunities within the network.\n\n"
        "- Publish collaboration, partnership, service or investment **opportunities**.\n"
        "- Specify the **capabilities** you need and your intended audience.\n"
        "- Choose the **visibility**: public, members, partners or executive.\n"
        "- OPRIA **reviews** each post before publication to maintain network quality.",
    ),
    "emoji_events": (
        "Challenges",
        "Real business problems the community helps solve.\n\n"
        "- An organization or partner presents a specific **challenge**, its needs and deadline.\n"
        "- Members and organizations with the right capabilities can **propose solutions**.\n"
        "- OPRIA moderates and supports the process so proposals reach the right people.",
    ),
    "diversity_3": (
        "Relationships",
        "Purposeful professional connections, not a mass directory.\n\n"
        "- Explore the **directory** by industry, specialty or country.\n"
        "- **Request a connection** and share your contact details only when you choose.\n"
        "- Join **events and webinars** to meet other members.\n"
        "- Guidance is **personal**: we talk with you on WhatsApp to understand your needs.",
    ),
    "rocket_launch": (
        "Projects with OPRIA",
        "Work with the OPRIA team to put an idea into practice.\n\n"
        "- **Business guidance** to define the scope, partners and next steps.\n"
        "- Access to network **content and services**, free or paid depending on your membership.\n"
        "- Support turning an opportunity or challenge into a **joint project**.\n"
        "- Everything is coordinated directly with OPRIA after an initial WhatsApp conversation.",
    ),
}

ENGLISH_ROLES = {
    "person": (
        "Individual Member",
        "**Your next contact could open up new perspectives.**\n\n"
        "Discover people, ideas and opportunities aligned with your professional interests.\n\n"
        "- Explore the network and request connections at your own pace.\n"
        "- Browse opportunities, challenges and events available to your membership.\n"
        "- Share your contact details when you decide.\n\n"
        "Access to paid content is coordinated with OPRIA.",
    ),
    "handshake": (
        "Business Partner",
        "**Connect your capabilities with new opportunities.**\n\n"
        "As a business partner, connect with professionals and organizations looking to "
        "collaborate, share ideas and tackle challenges.\n\n"
        "- Discover opportunities and submit proposals to available challenges.\n"
        "- Grow your network with connections relevant to your business.\n"
        "- With OPRIA's permission, publish opportunities and events to promote your initiatives.",
    ),
    "apartment": (
        "Organization",
        "**Take your organization's ambitions further, together.**\n\n"
        "Find connections and capabilities that can help your team explore new business possibilities.\n\n"
        "- Represent your organization and manage your team according to your permissions.\n"
        "- Discover opportunities and submit proposals to available challenges.\n"
        "- With OPRIA's permission, share your organization's opportunities, challenges and events.",
    ),
}


def localized_item(item, translations):
    icon, title, text, filename = item
    if st.session_state.get("language", DEFAULT_LANGUAGE) == "en":
        title, text = translations[icon]
    return icon, title, text, filename


def render_pdf_download(title, filename):
    english_filename = f"{Path(filename).stem}_EN{Path(filename).suffix}"
    downloads = (
        (
            "spanish",
            filename,
            t("landing.pdf.language.spanish"),
            t("landing.download.spanish"),
        ),
        (
            "english",
            english_filename,
            t("landing.pdf.language.english"),
            t("landing.download.english"),
        ),
    )
    for column, (language, download_filename, language_name, label) in zip(
        st.columns(2), downloads
    ):
        path = PDFS_DIR / download_filename
        try:
            pdf = path.read_bytes()
        except OSError:
            logger.exception("No se pudo leer el PDF de %s: %s", title, path)
            column.error(
                t(
                    "landing.pdf_error",
                    title=title,
                    language=language_name,
                )
            )
            continue

        with column:
            st.download_button(
                label=label,
                data=pdf,
                file_name=download_filename,
                mime="application/pdf",
                key=f"download_{filename}_{language}",
            )


def render_landing():
    render_hero(
        t("landing.hero.title"),
        t("landing.hero.subtitle"),
        video_url="https://youtu.be/PTXg3nBTNIQ",
        english_video_url="https://www.youtube.com/watch?v=HeUK4_riSgo",
    )

    st.markdown(f"#### {t('landing.topics')}")
    for item in TOPICS:
        icon, title, text, filename = localized_item(item, ENGLISH_TOPICS)
        with st.expander(title, icon=f":material/{icon}:"):
            st.markdown(text)
            render_pdf_download(title, filename)

    with st.expander(t("landing.showcase"), icon=":material/storefront:"):
        render_showcase()

    st.markdown(f"#### {t('landing.roles')}")
    for col, item in zip(st.columns(3), ROLES):
        icon, title, text, filename = localized_item(item, ENGLISH_ROLES)
        with col, st.expander(title, icon=f":material/{icon}:"):
            st.markdown(text)
            render_pdf_download(title, filename)

    st.caption(t("landing.privacy"))
