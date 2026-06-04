import streamlit as st

import api_client
from components.architecture_display import (
    architecture_to_markdown,
    architecture_to_pdf_bytes,
    display_architecture_diagram,
    display_architecture_section,
    display_data_flow_diagram,
    display_tech_stack,
)
from components.cards import render_empty_state
from custom_styles import get_global_css, page_header
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("3D Architecture Visualization", "Visualize detected stack, flow, and key files.", "◇"),
    unsafe_allow_html=True,
)

PATTERN_RESOURCES = {
    "client-server": "https://developer.mozilla.org/en-US/docs/Learn/Common_questions/Web_mechanics/Client-Server_overview",
    "monolith": "https://martinfowler.com/bliki/MonolithFirst.html",
    "async processing": "https://docs.python.org/3/library/asyncio.html",
}

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

if "architecture_summaries" not in st.session_state:
    st.session_state["architecture_summaries"] = {}

repo_name = select_repo("Repository", repos, key="architecture-repo")
refresh = st.checkbox("Refresh cached summary")

if st.button("Generate Architecture Summary", type="primary"):
    try:
        with st.spinner("Analyzing architecture..."):
            summary = api_client.architecture_summary(
                backend_url(),
                repo_name=repo_name,
                cache_architecture_summary=True,
                refresh=refresh,
            )
            st.session_state["architecture_summaries"][repo_name] = summary
    except api_client.APIError as error:
        show_api_error(error)

summary = st.session_state["architecture_summaries"].get(repo_name)

if not summary:
    render_empty_state(
        "No architecture summary yet",
        "Generate a summary to inspect the stack, data flow, key files, and design patterns.",
    )
    st.stop()

st.caption(f"Generated at: {summary['generated_at']}")
display_tech_stack(
    summary["frontend"],
    summary["backend"],
    summary["database"],
    summary["auth"],
)
display_architecture_diagram(summary)

markdown_summary = architecture_to_markdown(summary)

export_col1, export_col2 = st.columns(2)

with export_col1:
    copy_button(
        "Copy Architecture as Markdown",
        markdown_summary,
        key=f"copy-architecture-{repo_name}",
    )

with export_col2:
    st.download_button(
        "Export as PDF",
        architecture_to_pdf_bytes(summary),
        file_name=f"{repo_name}-architecture.pdf",
        mime="application/pdf",
    )

if st.button("Open README Generator"):
    st.session_state["selected_repo"] = repo_name
    st.switch_page("pages/8_readme.py")

if st.button("Open Setup Guide"):
    st.session_state["selected_repo"] = repo_name
    st.switch_page("pages/11_setup_guide.py")

if st.button("Open Bug Finder"):
    st.session_state["selected_repo"] = repo_name
    st.switch_page("pages/9_bug_finder.py")

st.subheader("AI Summary")
st.write(summary["architecture"])

tabs = st.tabs(
    [
        "Frontend",
        "Backend",
        "Database",
        "Authentication",
        "API Design",
        "Data Flow",
        "Architecture Patterns",
    ]
)

with tabs[0]:
    display_architecture_section(
        "Frontend Architecture",
        summary["frontend"]["description"],
        "FE",
    )

with tabs[1]:
    display_architecture_section(
        "Backend Architecture",
        summary["backend"]["description"],
        "BE",
    )

with tabs[2]:
    display_architecture_section(
        "Data Storage",
        summary["database"]["description"],
        "DB",
    )

with tabs[3]:
    display_architecture_section(
        "Authentication and Authorization",
        summary["auth"]["description"],
        "AUTH",
    )

with tabs[4]:
    display_architecture_section(
        "API Design",
        summary["api_style"]["description"],
        "API",
    )

with tabs[5]:
    display_data_flow_diagram(summary["main_flow"])

with tabs[6]:
    for pattern in summary["patterns"]:
        with st.container(border=True):
            st.markdown(f"**{pattern}**")
            st.caption(
                "Why it matters: this pattern describes how responsibilities are "
                "organized so the codebase is easier to understand and change."
            )
            resource_url = PATTERN_RESOURCES.get(pattern)

            if resource_url:
                st.markdown(f"[Learn more about {pattern}]({resource_url})")

st.subheader("Key Files")

for file_path in summary["key_files"]:
    col1, col2 = st.columns([4, 1])
    col1.code(file_path)

    if col2.button("Open", key=f"architecture-open-{file_path}"):
        st.session_state["selected_repo"] = repo_name
        st.session_state["selected_file_path"] = file_path
        st.switch_page("pages/3_files.py")
