"""Global OPRIA look and feel: CSS, logo and reusable page header."""

import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st
from translations import t

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
LOGO_PATH = ASSETS_DIR / "logo.svg"
MARK_PATH = ASSETS_DIR / "mark.svg"
CSS_PATH = ASSETS_DIR / "styles" / "main.css"


@lru_cache(maxsize=None)
def _read_text(path):
    return Path(path).read_text(encoding="utf-8")


def logo_data_uri():
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def apply_theme():
    st.logo(str(LOGO_PATH), icon_image=str(MARK_PATH), size="large")
    st.markdown(f"<style>{_read_text(CSS_PATH)}</style>", unsafe_allow_html=True)


def render_hero(title_html, subtitle, video_url=None, english_video_url=None):
    if video_url:
        with st.container(key="landing_hero"):
            if english_video_url:
                text_col, video_col, english_video_col = st.columns(
                    [2, 1, 1], vertical_alignment="center"
                )
            else:
                text_col, video_col = st.columns(
                    [2, 1], vertical_alignment="center"
                )
            with text_col:
                st.markdown(
                    f"""
                    <div class="opria-hero-copy">
                      <img src="{logo_data_uri()}" alt="OPRIA"/>
                      <h1>{title_html}</h1>
                      <p>{subtitle}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with video_col:
                st.video(video_url)
                st.caption(t("landing.video"))
            if english_video_url:
                with english_video_col:
                    st.video(english_video_url)
                    st.caption(t("landing.video.english"))
        return
    st.markdown(
        f"""
        <div class="opria-hero">
          <img src="{logo_data_uri()}" alt="OPRIA"/>
          <h1>{title_html}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_header(icon, title, subtitle=None):
    st.markdown(f"## :red[:material/{icon}:] {title}")
    if subtitle:
        st.caption(subtitle)
