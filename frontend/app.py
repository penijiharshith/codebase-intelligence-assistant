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

PAGE_DEFS = [
    ("pages/1_home.py", "Home", "🏠"),
    ("pages/2_repositories.py", "Repositories", "📚"),
    ("pages/3_files.py", "File Browser", "📁"),
    ("pages/4_chat.py", "Chat", "💬"),
    ("pages/5_search.py", "Search", "🔍"),
    ("pages/6_citations.py", "Citations", "✨"),
    ("pages/7_architecture.py", "Architecture", "🏗️"),
    ("pages/8_readme.py", "README", "📖"),
    ("pages/9_bug_finder.py", "Bug Finder", "🐛"),
    ("pages/10_security.py", "Security", "🔒"),
    ("pages/11_setup_guide.py", "Setup Guide", "⚙️"),
]
pages = [
    st.Page(page_path, title=page_title, icon=page_icon)
    for page_path, page_title, page_icon in PAGE_DEFS
]
selected_page = st.navigation(pages, position="hidden")

st.markdown(get_global_css(), unsafe_allow_html=True)
backend_online = is_backend_online(st.session_state["backend_url"])

with st.sidebar:
    st.markdown(
        """
        <div style="padding:12px 4px 12px;">
            <div style="align-items:center;display:flex;gap:10px;">
                <div style="
                    align-items:center;
                    background:linear-gradient(135deg,#22D3EE,#7C3AED);
                    border-radius:10px;
                    box-shadow:0 0 24px rgba(34,211,238,0.18);
                    color:white;
                    display:flex;
                    font-size:16px;
                    font-weight:800;
                    height:34px;
                    justify-content:center;
                    width:34px;
                ">C</div>
                <div>
                    <div style="font-size:12px;font-weight:800;color:#F8FAFC;line-height:1.2;">Codebase</div>
                    <div style="font-size:10px;color:#A7B4C8;line-height:1.2;">Intelligence Assistant</div>
                </div>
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
            background:#0E1424;
            border:1px solid #22304A;
            border-radius:8px;
            display:flex;
            gap:8px;
            margin:4px 4px 16px;
            padding:8px 10px;
        ">
            <span style="
                background:{dot_color};
                border-radius:50%;
                box-shadow:0 0 8px {dot_color};
                display:inline-block;
                height:8px;
                width:8px;
            "></span>
            <span style="color:#A7B4C8;font-size:12px;font-weight:600;">{status_text}</span>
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
            padding:0 8px;
            text-transform:uppercase;
        ">Navigation</div>
        """,
        unsafe_allow_html=True,
    )

    for page_path, page_title, page_icon in PAGE_DEFS:
        st.page_link(page_path, label=page_title, icon=page_icon)

selected_page.run()
