import html
import json

import streamlit as st
import streamlit.components.v1 as components

import api_client


LANGUAGE_COLORS = {
    "python": "#bfdbfe",
    "javascript": "#fde68a",
    "javascriptreact": "#fde68a",
    "typescript": "#bae6fd",
    "typescriptreact": "#bae6fd",
    "java": "#fecaca",
    "markdown": "#d9f99d",
    "json": "#e9d5ff",
    "yaml": "#fed7aa",
    "toml": "#ddd6fe",
    "sql": "#bbf7d0",
    "html": "#fecdd3",
    "css": "#c7d2fe",
}

LANGUAGE_ICONS = {
    "python": "🐍",
    "javascript": "JS",
    "javascriptreact": "JSX",
    "typescript": "TS",
    "typescriptreact": "TSX",
    "java": "☕",
    "markdown": "MD",
    "json": "{}",
    "yaml": "YML",
    "toml": "TOML",
    "sql": "SQL",
    "html": "HTML",
    "css": "CSS",
}


def set_backend_url(default_url: str) -> None:
    cleaned_url = default_url.strip().rstrip("/")

    if not cleaned_url:
        cleaned_url = "http://localhost:8000"

    st.session_state["backend_url"] = cleaned_url


def backend_url() -> str:
    return st.session_state.get("backend_url", "http://localhost:8000")


def render_backend_health(base_url: str) -> None:
    try:
        api_client.health_check(base_url)
    except api_client.APIError:
        st.warning("Backend offline")
        return

    st.success("Backend online")


def mask_secret(secret: str | None) -> str:
    if not secret:
        return "not set"

    if len(secret) <= 8:
        return "****"

    return f"{secret[:4]}...{secret[-4:]}"


def language_badge(language: str) -> str:
    color = LANGUAGE_COLORS.get(language.lower(), "#e2e8f0")
    safe_language = html.escape(language or "text")

    return (
        f'<span class="language-badge" style="background:{color};">'
        f"{safe_language}</span>"
    )


def file_icon(language: str) -> str:
    """Return a compact icon/label for a source file language."""
    return LANGUAGE_ICONS.get((language or "").lower(), "📄")


def copy_button(label: str, text: str, key: str, height: int = 42) -> None:
    """Render a browser clipboard button for text snippets and citations."""
    safe_label = html.escape(label)
    components.html(
        f"""
        <button
            title="Copy to clipboard"
            style="
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: #f8fafc;
                color: #0f172a;
                cursor: pointer;
                font: 14px sans-serif;
                padding: 7px 12px;
            "
            onclick='navigator.clipboard.writeText({json.dumps(text)})'
            data-key="{html.escape(key)}"
        >
            {safe_label}
        </button>
        """,
        height=height,
    )


def repo_names(repos_payload: dict) -> list[str]:
    return [repo["repo_name"] for repo in repos_payload.get("repos", [])]


def render_repo_metrics(repo_name: str, total_files: int, total_chunks: int) -> None:
    col1, col2, col3 = st.columns(3)
    col1.metric("Repository", repo_name)
    col2.metric("Files", total_files)
    col3.metric("Chunks", total_chunks)


def select_repo(label: str, repos: list[str], key: str) -> str | None:
    selected_repo = st.session_state.get("selected_repo")
    index = repos.index(selected_repo) if selected_repo in repos else 0

    return st.selectbox(label, repos, index=index, key=key)


def show_api_error(error: Exception) -> None:
    st.error(str(error))
