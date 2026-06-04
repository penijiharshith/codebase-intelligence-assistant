import html
import json

import streamlit as st

import api_client
from theme_config import LANG_COLORS, THEME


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
    "php": "PHP",
}


def set_backend_url(default_url: str) -> None:
    cleaned_url = default_url.strip().rstrip("/")

    if not cleaned_url:
        cleaned_url = "http://localhost:8000"

    st.session_state["backend_url"] = cleaned_url


def backend_url() -> str:
    return st.session_state.get("backend_url", "http://localhost:8000")


def render_backend_health(base_url: str) -> None:
    if not is_backend_online(base_url):
        st.warning("Backend offline")
        return

    st.success("Backend online")


def is_backend_online(base_url: str) -> bool:
    try:
        api_client.health_check(base_url)
    except api_client.APIError:
        return False

    return True


def language_badge(language: str) -> str:
    color = LANG_COLORS.get(language.lower(), LANG_COLORS["default"])
    safe_language = html.escape(language or "text")

    return (
        f'<span class="language-badge" style="background:{color}24;'
        f'border:1px solid {color}55;color:{color};">'
        f"{safe_language}</span>"
    )


def file_icon(language: str) -> str:
    """Return a compact icon/label for a source file language."""
    return LANGUAGE_ICONS.get((language or "").lower(), "📄")


def copy_button(label: str, text: str, key: str, height: int = 42) -> None:
    """Render a browser clipboard button for text snippets and citations."""
    safe_label = html.escape(label)
    button_html = f"""
        <button
            title="Copy to clipboard"
            style="
                border: 1px solid {THEME['border']};
                border-radius: 8px;
                background: {THEME['surface_elevated']};
                color: {THEME['text']};
                cursor: pointer;
                font: 14px sans-serif;
                padding: 8px 12px;
            "
            onclick='navigator.clipboard.writeText({json.dumps(text)})'
            data-key="{html.escape(key)}"
        >
            {safe_label}
        </button>
    """
    st.iframe(button_html, height=height)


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
