import html

import streamlit as st


def render_code_snippet(
    code: str,
    language: str = "text",
    file_path: str | None = None,
    lines: str | None = None,
) -> None:
    safe_code = html.escape(code or "")
    safe_file = html.escape(file_path or "Code snippet")
    safe_language = html.escape((language or "text").upper())
    line_text = html.escape(f"Lines {lines}" if lines else safe_language)

    st.markdown(
        f"""
        <div class="cia-code-shell">
            <div class="cia-code-header">
                <span>{safe_file}</span>
                <span>{line_text}</span>
            </div>
            <pre><code>{safe_code}</code></pre>
        </div>
        """,
        unsafe_allow_html=True,
    )
