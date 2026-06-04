import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from components.effects_3d import add_3d_background
from components.header import render_header
from custom_styles import get_theme_css
from ui_helpers import is_backend_online, render_backend_health, set_backend_url


FRONTEND_DIR = Path(__file__).resolve().parent
BACKEND_ENV = FRONTEND_DIR.parent / "backend" / ".env"
load_dotenv(BACKEND_ENV)
load_dotenv(FRONTEND_DIR / ".env", override=True)

st.set_page_config(
    page_title="Codebase Intelligence Assistant",
    page_icon="🔍",
    layout="wide",
)

default_backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")

if "backend_url" not in st.session_state:
    set_backend_url(default_backend_url)

if "theme" not in st.session_state:
    st.session_state["theme"] = "light"

st.markdown(get_theme_css(st.session_state["theme"]), unsafe_allow_html=True)
add_3d_background()
backend_online = is_backend_online(st.session_state["backend_url"])

with st.sidebar:
    st.title("Codebase AI")
    render_backend_health(st.session_state["backend_url"])

    st.divider()
    st.caption("Display")
    theme_col1, theme_col2 = st.columns(2)

    with theme_col1:
        if st.button("Light", use_container_width=True):
            st.session_state["theme"] = "light"
            st.rerun()

    with theme_col2:
        if st.button("Dark", use_container_width=True):
            st.session_state["theme"] = "dark"
            st.rerun()

render_header(backend_online)

pages = [
    st.Page("pages/1_home.py", title="Home"),
    st.Page("pages/2_repositories.py", title="Repositories"),
    st.Page("pages/3_files.py", title="Files"),
    st.Page("pages/4_chat.py", title="Chat"),
    st.Page("pages/5_search.py", title="Search"),
    st.Page("pages/6_citations.py", title="Citations"),
    st.Page("pages/7_architecture.py", title="Architecture"),
    st.Page("pages/8_readme.py", title="README"),
    st.Page("pages/9_bug_finder.py", title="Bug Finder"),
    st.Page("pages/10_security.py", title="Security"),
    st.Page("pages/11_setup_guide.py", title="Setup Guide"),
]

selected_page = st.navigation(pages)
selected_page.run()
