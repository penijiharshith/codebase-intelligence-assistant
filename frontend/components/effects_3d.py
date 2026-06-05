import html

import streamlit as st

from theme_config import THEME


def add_3d_background() -> None:
    """Register motion classes used by cards and diagrams."""
    st.markdown(
        """
        <style>
        .cia-layered-surface {
            position: relative;
        }
        .cia-layered-surface::after {
            border: 1px solid rgba(5, 150, 105, 0.16);
            border-radius: inherit;
            content: "";
            inset: 6px -6px -6px 6px;
            pointer-events: none;
            position: absolute;
            z-index: -1;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_floating_card(title: str, label: str) -> None:
    st.markdown(
        f"""
        <div class="cia-card cia-floating" style="text-align:center;">
            <div style="color:{THEME['primary']}; font-size:1.5rem; font-weight:800;">
                {html.escape(label)}
            </div>
            <h4 style="margin:0.25rem 0 0 0;">{html.escape(title)}</h4>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_glowing_title(text: str) -> None:
    st.markdown(
        f"""
        <h1 style="
            color:{THEME['primary']};
            font-size:clamp(1.8rem, 3vw, 2.6rem);
            margin:0;
        ">{html.escape(text)}</h1>
        """,
        unsafe_allow_html=True,
    )
