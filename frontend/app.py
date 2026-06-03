import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from ui_helpers import render_backend_health, set_backend_url


FRONTEND_DIR = Path(__file__).resolve().parent
BACKEND_ENV = FRONTEND_DIR.parent / "backend" / ".env"
load_dotenv(BACKEND_ENV)
load_dotenv(FRONTEND_DIR / ".env", override=True)

st.set_page_config(
    page_title="Codebase Intelligence Assistant",
    page_icon="🔍",
    layout="wide",
)

st.markdown(
    """
    <style>
        .language-badge {
            border-radius: 6px;
            color: #0f172a;
            display: inline-block;
            font-size: 0.78rem;
            font-weight: 700;
            margin: 0 0 0.25rem 0;
            padding: 0.15rem 0.45rem;
        }
        .repo-card {
            border: 1px solid #d9dee7;
            border-radius: 8px;
            padding: 1rem;
        }
        .muted {
            color: #64748b;
            font-size: 0.9rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

default_backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")

if "backend_url" not in st.session_state:
    set_backend_url(default_backend_url)

with st.sidebar:
    st.title("Codebase AI")
    backend_url = st.text_input(
        "Backend URL",
        value=st.session_state["backend_url"],
    )
    set_backend_url(backend_url)
    render_backend_health(st.session_state["backend_url"])

    st.divider()
    st.caption("AI provider")
    st.text("Active provider: Ollama")
    st.text("Local model: qwen2.5-coder:3b")

    openai_configured = bool(os.getenv("OPENAI_API_KEY"))
    gemini_configured = bool(os.getenv("GEMINI_API_KEY"))
    st.text(f"OpenAI fallback: {'Configured' if openai_configured else 'Not configured'}")
    st.text(f"Gemini fallback: {'Configured' if gemini_configured else 'Not configured'}")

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
