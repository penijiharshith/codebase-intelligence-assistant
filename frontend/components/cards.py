import html

import streamlit as st

from theme_config import THEME


def render_card(
    title: str,
    content: str,
    icon: str = "",
    variant: str = "default",
) -> None:
    safe_title = html.escape(title)
    safe_content = html.escape(content)
    safe_icon = html.escape(icon)

    if variant == "gradient":
        background = THEME["surface"]
        title_color = THEME["text"]
        content_color = THEME["text_secondary"]
        border = THEME["primary"]
    elif variant == "highlight":
        background = THEME["primary_glow_sm"]
        title_color = THEME["text"]
        content_color = THEME["text_secondary"]
        border = THEME["primary"]
    elif variant == "glass":
        background = THEME["surface_glass"]
        title_color = THEME["text"]
        content_color = THEME["text_secondary"]
        border = THEME["border"]
    else:
        background = THEME["surface"]
        title_color = THEME["text"]
        content_color = THEME["text_secondary"]
        border = THEME["border"]

    icon_html = (
        f'<div style="font-size:1.85rem; min-width:2.2rem;">{safe_icon}</div>'
        if safe_icon
        else ""
    )

    st.markdown(
        f"""
        <div class="cia-card cia-depth" style="background:{background}; border-color:{border};">
            <div style="display:flex; gap:0.9rem; align-items:flex-start;">
                {icon_html}
                <div>
                    <h3 style="color:{title_color}; margin:0 0 0.35rem 0; font-size:1.08rem;">
                        {safe_title}
                    </h3>
                    <p style="color:{content_color}; margin:0; line-height:1.55;">
                        {safe_content}
                    </p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(label: str, value: str | int, icon: str = "", accent: str | None = None) -> None:
    safe_label = html.escape(label)
    safe_value = html.escape(str(value))
    safe_icon = html.escape(icon)
    accent_color = accent or THEME["primary"]

    st.markdown(
        f"""
        <div class="cia-stat-card cia-depth" style="border-left-color:{accent_color};">
            <div style="display:flex; justify-content:space-between; gap:0.75rem;">
                <div>
                    <div class="cia-stat-label">{safe_label}</div>
                    <div class="cia-stat-value">{safe_value}</div>
                </div>
                <div style="color:{accent_color}; font-size:1.45rem; font-weight:800;">
                    {safe_icon}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_badge(label: str, color: str | None = None) -> None:
    badge_color = color or THEME["primary"]

    st.markdown(
        (
            f'<span class="cia-badge" style="background:{badge_color}22; '
            f'color:{badge_color}; border:1px solid {badge_color}44;">'
            f"{html.escape(label)}</span>"
        ),
        unsafe_allow_html=True,
    )


def render_progress_bar(value: float, label: str | None = None) -> None:
    safe_value = max(0.0, min(1.0, float(value)))
    percent = int(safe_value * 100)
    safe_label = html.escape(label or f"{percent}%")

    st.markdown(
        f"""
        <div style="display:flex; justify-content:space-between; gap:1rem; margin-bottom:0.35rem;">
            <span class="muted">{safe_label}</span>
            <strong>{percent}%</strong>
        </div>
        <div class="cia-progress"><span style="width:{percent}%"></span></div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, message: str) -> None:
    render_card(title=title, content=message, variant="highlight")
