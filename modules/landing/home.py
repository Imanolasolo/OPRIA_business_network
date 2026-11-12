import logging
from pathlib import Path

import streamlit as st

from modules.components.theme import render_hero
from modules.components.showcase import render_showcase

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


def render_pdf_download(title, filename):
    path = PDFS_DIR / filename
    try:
        pdf = path.read_bytes()
    except OSError:
        logger.exception("No se pudo leer el PDF de %s: %s", title, path)
        st.error(f"No se pudo cargar el PDF de {title}. Inténtalo más tarde.")
        return

    st.download_button(
        label=f"Descargar PDF de {title}",
        data=pdf,
        file_name=filename,
        mime="application/pdf",
        key=f"download_{filename}",
    )


def render_landing():
    render_hero(
        "Conexiones, oportunidades y <span>negocios</span>",
        "Aquí los negocios empiezan con las personas adecuadas. Descubre oportunidades, "
        "resuelve desafíos reales y construye alianzas de confianza con profesionales y "
        "organizaciones que comparten tu ambición, con el respaldo y la asesoría cercana de OPRIA.",
        video_url="https://youtu.be/PTXg3nBTNIQ",
    )

    st.markdown("#### Qué puedes hacer en la plataforma")
    for icon, title, text, filename in TOPICS:
        with st.expander(title, icon=f":material/{icon}:"):
            st.markdown(text)
            render_pdf_download(title, filename)

    with st.expander("Escaparate", icon=":material/storefront:"):
        render_showcase()

    st.markdown("#### Elige cómo quieres participar")
    for col, (icon, title, text, filename) in zip(st.columns(3), ROLES):
        with col, st.expander(title, icon=f":material/{icon}:"):
            st.markdown(text)
            render_pdf_download(title, filename)

    st.caption(
        ":material/lock: Los perfiles y datos de contacto tienen controles de privacidad; "
        "las publicaciones se revisan antes de su difusión."
    )
