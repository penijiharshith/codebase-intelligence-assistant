import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from custom_styles import get_global_css
from ui_helpers import is_backend_online, set_backend_url


FRONTEND_DIR = Path(__file__).resolve().parent
BACKEND_ENV = FRONTEND_DIR.parent / "backend" / ".env"
load_dotenv(BACKEND_ENV)
load_dotenv(FRONTEND_DIR / ".env", override=True)

st.set_page_config(
    page_title="Codebase Intelligence",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

default_backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")

if "backend_url" not in st.session_state:
    set_backend_url(default_backend_url)

st.markdown(get_global_css(), unsafe_allow_html=True)
backend_online = is_backend_online(st.session_state["backend_url"])

with st.sidebar:
    st.markdown(
        """
        <div style="padding:16px 4px 8px;">
            <div style="
                background: linear-gradient(135deg, #6366F1, #8B5CF6);
                border-radius:12px;
                padding:16px;
                text-align:center;
                margin-bottom:16px;
                box-shadow:0 0 28px rgba(99,102,241,0.15);
            ">
                <div style="font-size:28px;margin-bottom:6px;">🔍</div>
                <div style="font-size:16px;font-weight:700;color:white;">Codebase Intelligence</div>
                <div style="font-size:11px;color:rgba(255,255,255,0.72);margin-top:2px;">AI-Powered Code Analysis</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    dot_color = "#10B981" if backend_online else "#EF4444"
    status_text = "Backend Online" if backend_online else "Backend Offline"
    st.markdown(
        f"""
        <div style="
            align-items:center;
            background:#111118;
            border:1px solid #2A2A35;
            border-radius:8px;
            display:flex;
            gap:8px;
            margin-bottom:16px;
            padding:10px 14px;
        ">
            <span style="
                background:{dot_color};
                border-radius:50%;
                box-shadow:0 0 8px {dot_color};
                display:inline-block;
                height:8px;
                width:8px;
            "></span>
            <span style="color:#94A3B8;font-size:13px;font-weight:500;">{status_text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="
            color:#64748B;
            font-size:11px;
            font-weight:600;
            letter-spacing:0;
            margin-bottom:8px;
            padding:0 4px;
            text-transform:uppercase;
        ">Navigation</div>
        """,
        unsafe_allow_html=True,
    )

pages = [
    st.Page("pages/1_home.py", title="Home", icon="🏠"),
    st.Page("pages/2_repositories.py", title="Repositories", icon="📚"),
    st.Page("pages/3_files.py", title="File Browser", icon="📁"),
    st.Page("pages/4_chat.py", title="Chat", icon="💬"),
    st.Page("pages/5_search.py", title="Search", icon="🔍"),
    st.Page("pages/6_citations.py", title="Citations", icon="✨"),
    st.Page("pages/7_architecture.py", title="Architecture", icon="🏗️"),
    st.Page("pages/8_readme.py", title="README", icon="📖"),
    st.Page("pages/9_bug_finder.py", title="Bug Finder", icon="🐛"),
    st.Page("pages/10_security.py", title="Security", icon="🔒"),
    st.Page("pages/11_setup_guide.py", title="Setup Guide", icon="⚙️"),
]

selected_page = st.navigation(pages)
selected_page.run()
