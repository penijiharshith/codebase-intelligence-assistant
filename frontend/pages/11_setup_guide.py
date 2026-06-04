import textwrap

import streamlit as st

import api_client
from components.setup_display import (
    difficulty_badge,
    display_checklist,
    display_env_variables_table,
    display_prerequisite,
    display_setup_step,
    display_troubleshooting,
)
from custom_styles import get_global_css, page_header, stat_card
from theme_config import THEME
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Documentation & Setup Guide Generator", "Generate onboarding instructions, environment notes, and run commands.", "▣"),
    unsafe_allow_html=True,
)


def setup_guide_to_pdf_bytes(guide: dict) -> bytes:
    """Create a compact printable PDF from a generated setup guide."""
    lines = [
        f"Setup Guide: {guide.get('repo_name', 'repository')}",
        f"Generated at: {guide.get('generated_at', 'unknown')}",
        f"Difficulty: {guide.get('difficulty', 'beginner')}",
        f"Estimated time: {guide.get('total_estimated_time', 'unknown')}",
        "",
    ]
    lines.extend(guide.get("setup_guide", "").splitlines()[:60])

    return _text_to_simple_pdf(lines)


def _text_to_simple_pdf(lines: list[str]) -> bytes:
    escaped_lines = []

    for line in lines[:70]:
        wrapped_lines = textwrap.wrap(line, width=95) or [""]

        for wrapped_line in wrapped_lines:
            escaped = (
                wrapped_line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            escaped_lines.append(escaped)

    content_lines = ["BT", "/F1 10 Tf", "50 780 Td", "14 TL"]

    for line in escaped_lines:
        content_lines.append(f"({line}) Tj")
        content_lines.append("T*")

    content_lines.append("ET")
    content_stream = "\n".join(content_lines).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n"
        + content_stream
        + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )

    return bytes(pdf)


def flatten_checklist(sections: dict) -> list[dict]:
    checklist = []
    checklist.extend(sections.get("installation", {}).get("steps", []))

    for variable in sections.get("environment", {}).get("variables", []):
        checklist.append(
            {
                "title": f"Set {variable.get('name', 'environment variable')}",
            }
        )

    checklist.extend(sections.get("verification", {}).get("steps", []))
    return checklist


def print_button() -> None:
    print_button_html = """
        <button
            onclick="window.print()"
            style="
                border: 1px solid {THEME['border']};
                border-radius: 8px;
                background: {THEME['surface_elevated']};
                color: {THEME['text']};
                cursor: pointer;
                font: 14px sans-serif;
                padding: 7px 12px;
            "
        >
            Print Guide
        </button>
    """
    st.iframe(print_button_html, height=44)


try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

if "setup_guides" not in st.session_state:
    st.session_state["setup_guides"] = {}

repo_name = select_repo("Repository", repos, key="setup-guide-repo")
refresh = st.checkbox("Refresh cached guide")

if st.button("Generate Setup Guide", type="primary"):
    try:
        with st.spinner("Generating setup instructions..."):
            guide = api_client.setup_guide(
                backend_url(),
                repo_name=repo_name,
                cache_setup_guide=True,
                refresh=refresh,
            )
            st.session_state["setup_guides"][repo_name] = guide
    except api_client.APIError as error:
        show_api_error(error)

guide = st.session_state["setup_guides"].get(repo_name)

if not guide:
    st.info("Generate a setup guide to get installation and configuration steps.")
    st.stop()

sections = guide.get("sections", {})
st.caption(
    f"Generated at: {guide['generated_at']} · "
    f"Cache: {guide.get('cache_status', 'unknown')}"
)
meta_col1, meta_col2, meta_col3 = st.columns(3)
meta_col1.markdown(
    stat_card("Estimated time", guide.get("total_estimated_time", "unknown"), "Time"),
    unsafe_allow_html=True,
)
meta_col2.markdown(difficulty_badge(guide.get("difficulty", "beginner")), unsafe_allow_html=True)
meta_col3.markdown(
    stat_card("Checklist items", str(len(flatten_checklist(sections))), "List"),
    unsafe_allow_html=True,
)

action_col1, action_col2, action_col3 = st.columns(3)

with action_col1:
    copy_button(
        "Copy Full Guide",
        guide.get("setup_guide", ""),
        key=f"copy-setup-guide-{repo_name}",
    )

with action_col2:
    print_button()

with action_col3:
    st.download_button(
        "Download as PDF",
        setup_guide_to_pdf_bytes(guide),
        file_name=f"{repo_name}-setup-guide.pdf",
        mime="application/pdf",
    )

quick_tab, full_tab, checklist_tab = st.tabs(["Quick Start", "Full Guide", "Checklist"])

with quick_tab:
    st.subheader("Prerequisites")

    for item in sections.get("prerequisites", {}).get("items", []):
        display_prerequisite(item if isinstance(item, dict) else {"name": str(item)})

    st.subheader("Install Dependencies")

    for index, step in enumerate(sections.get("installation", {}).get("steps", [])[:3], start=1):
        display_setup_step(step, index)

    st.subheader("Environment Variables")
    display_env_variables_table(sections.get("environment", {}).get("variables", []))
    example_env = sections.get("environment", {}).get("example_env", "")

    if example_env:
        st.code(example_env, language="env")
        copy_button(
            "Copy .env example",
            example_env,
            key=f"copy-env-example-{repo_name}",
        )

    st.subheader("Run the Project")
    running = sections.get("running", {})

    for label in ["backend", "frontend", "concurrent", "docker"]:
        command = running.get(label)

        if command:
            st.markdown(f"**{label.title()}**")
            st.code(command, language="bash")
            copy_button(
                f"Copy {label} command",
                command,
                key=f"copy-{label}-run-{repo_name}",
            )

with full_tab:
    st.markdown(guide.get("setup_guide", ""))

    st.subheader("Troubleshooting")
    display_troubleshooting(sections.get("troubleshooting", {}).get("issues", []))

with checklist_tab:
    st.subheader("Setup Checklist")
    display_checklist(flatten_checklist(sections))
