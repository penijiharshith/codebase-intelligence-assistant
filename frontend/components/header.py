import html

import streamlit as st

from custom_styles import current_theme, get_active_theme_name


def render_header(backend_online: bool) -> None:
    theme = current_theme()
    status_color = theme["success"] if backend_online else theme["danger"]
    status_label = "Online" if backend_online else "Offline"
    theme_label = "Dark" if get_active_theme_name() == "dark" else "Light"

    st.markdown(
        f"""
        <div class="cia-hero cia-layered-surface">
            <div class="cia-header-grid">
                <div>
                    <div style="font-size:0.78rem; font-weight:800; opacity:0.82; text-transform:uppercase;">
                        AI code analysis workspace
                    </div>
                    <h1>Codebase Intelligence Assistant</h1>
                    <p>Import, index, search, explain, and document repositories from one focused interface.</p>
                </div>
                <div style="
                    background:rgba(255,255,255,0.14);
                    border:1px solid rgba(255,255,255,0.22);
                    border-radius:8px;
                    min-width:116px;
                    padding:0.75rem 0.9rem;
                    text-align:center;
                ">
                    <div style="font-size:0.72rem; opacity:0.76;">Backend</div>
                    <div style="align-items:center; display:flex; gap:0.42rem; justify-content:center; margin-top:0.2rem;">
                        <span class="cia-pulse" style="
                            background:{status_color};
                            border-radius:999px;
                            display:inline-block;
                            height:0.55rem;
                            width:0.55rem;
                        "></span>
                        <strong>{html.escape(status_label)}</strong>
                    </div>
                </div>
                <div style="
                    background:rgba(255,255,255,0.14);
                    border:1px solid rgba(255,255,255,0.22);
                    border-radius:8px;
                    min-width:104px;
                    padding:0.75rem 0.9rem;
                    text-align:center;
                ">
                    <div style="font-size:0.72rem; opacity:0.76;">Theme</div>
                    <strong>{html.escape(theme_label)}</strong>
                </div>
            </div>
        </div>
        <div style="height:1.15rem;"></div>
        """,
        unsafe_allow_html=True,
    )
