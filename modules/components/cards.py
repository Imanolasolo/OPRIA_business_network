import streamlit as st


def stat_card(icon, label, value):
    with st.container(border=True):
        st.markdown(f":red[:material/{icon}:] &nbsp;{label}")
        st.markdown(f'<p class="opria-stat-value">{value}</p>', unsafe_allow_html=True)


def chips(*items, red=()):
    html = "".join(
        f'<span class="opria-chip{" red" if item in red else ""}">{item}</span>'
        for item in items if item
    )
    st.markdown(html, unsafe_allow_html=True)
