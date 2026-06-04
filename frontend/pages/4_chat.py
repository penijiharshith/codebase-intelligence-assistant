import html
from datetime import datetime

import streamlit as st

import api_client
from components.citations import (
    add_citations,
    display_citations_list,
    format_sources_text,
)
from components.code_display import render_code_snippet
from custom_styles import chat_bubble_user, get_global_css, page_header
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error


def render_message_bubble(text: str, is_user: bool, timestamp: str | None = None) -> None:
    if is_user:
        st.markdown(chat_bubble_user(text), unsafe_allow_html=True)
        return

    role = "user" if is_user else "assistant"
    safe_text = html.escape(text).replace("\n", "<br>")
    safe_timestamp = html.escape(timestamp or "")
    timestamp_html = (
        f'<div style="font-size:0.75rem; opacity:0.72; margin-top:0.5rem;">{safe_timestamp}</div>'
        if timestamp
        else ""
    )

    st.markdown(
        f"""
        <div class="cia-message-row {role}">
            <div class="cia-message {role}">
                {safe_text}
                {timestamp_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_source_preview(source: dict) -> None:
    content = source.get("content") or "Content unavailable."
    line_range = f"{source.get('start_line', 0)}-{source.get('end_line', 0)}"
    render_code_snippet(
        "\n".join(content.splitlines()[:28]),
        language=source.get("language", "text"),
        file_path=source.get("file_path"),
        lines=line_range,
    )


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("AI Codebase Chat & Citations", "Ask code-aware questions and review exact source evidence.", "◈"),
    unsafe_allow_html=True,
)

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

control_col1, control_col2 = st.columns([2, 1])
repo_name = control_col1.selectbox(
    "Repository",
    repos,
    index=repos.index(st.session_state.get("selected_repo"))
    if st.session_state.get("selected_repo") in repos
    else 0,
    key="chat-repo",
)
top_k = control_col2.slider("Sources", min_value=1, max_value=20, value=5)

with st.container(border=True):
    st.markdown('<div class="stitch-kicker">Ask the indexed codebase</div>', unsafe_allow_html=True)
    question = st.text_area(
        "Question",
        placeholder="Ask how authentication, database access, routing, or setup works.",
        height=110,
    )
    st.caption(f"{len(question.strip())} characters")
    ask_col, clear_col = st.columns([3, 1])
    ask_clicked = ask_col.button("Ask Question", type="primary", use_container_width=True)
    clear_clicked = clear_col.button("Clear History", use_container_width=True)

if clear_clicked:
    st.session_state["chat_history"] = [
        item
        for item in st.session_state["chat_history"]
        if item["repo_name"] != repo_name
    ]
    st.rerun()

if ask_clicked:
    if len(question.strip()) < 5:
        st.error("Question must be at least 5 characters long.")
    else:
        try:
            with st.spinner("Reading relevant code and preparing an answer..."):
                answer = api_client.chat_repo(
                    backend_url(),
                    repo_name,
                    question.strip(),
                    top_k,
                )

                try:
                    search_payload = api_client.search_repo(
                        backend_url(),
                        repo_name,
                        question.strip(),
                        top_k,
                    )
                    answer["search_results"] = search_payload.get("results", [])
                except api_client.APIError:
                    answer["search_results"] = []

            answer["timestamp"] = datetime.now().strftime("%H:%M")
            sources_to_save = answer.get("search_results") or answer.get("sources", [])
            for source in sources_to_save:
                source["repo_name"] = repo_name
            add_citations(sources_to_save)
            st.session_state["chat_history"].append(answer)
        except api_client.APIError as error:
            show_api_error(error)

history = [
    item
    for item in st.session_state["chat_history"]
    if item["repo_name"] == repo_name
]

if not history:
    st.info("Ask a question to start a repository-aware conversation.")
    st.stop()

for index, item in enumerate(history):
    render_message_bubble(
        item["question"],
        is_user=True,
        timestamp=item.get("timestamp"),
    )

    with st.container(border=True):
        st.markdown("**Assistant**")
        st.markdown(item["answer"])
        st.caption(f"Chunks used: {item['chunks_used']}")

        source_results = item.get("search_results") or []
        fallback_sources = item.get("sources", [])
        sources = source_results or fallback_sources

        st.markdown(f"**Answer based on {len(sources)} code sources**")

        if sources:
            copy_button(
                "Copy all sources",
                format_sources_text(sources, item["repo_name"], style="markdown"),
                key=f"copy-chat-sources-{index}",
            )

            with st.expander("Sources", expanded=True):
                display_citations_list(sources)

            for result in source_results:
                with st.expander(
                    f"{result['file_path']} lines {result['start_line']}-{result['end_line']}"
                ):
                    render_source_preview(result)
