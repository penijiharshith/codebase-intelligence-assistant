import json

import streamlit as st
import streamlit.components.v1 as components

import api_client
from components.citations import add_citations, display_citation_card
from ui_helpers import backend_url, copy_button, language_badge, repo_names, select_repo, show_api_error
from utils.citation_formatter import format_citation_apa, format_citation_mla


st.title("Search")

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

repo_name = select_repo("Repository", repos, key="search-repo")
query = st.text_input("Search query", placeholder="login flow, database setup, API routes")
top_k = st.slider("Results", min_value=1, max_value=20, value=5)

if st.button("Search", type="primary"):
    if len(query.strip()) < 3:
        st.error("Search query must be at least 3 characters long.")
    else:
        try:
            with st.spinner("Searching..."):
                st.session_state["search_results"] = api_client.search_repo(
                    backend_url(),
                    repo_name,
                    query.strip(),
                    top_k,
                )
                for result in st.session_state["search_results"].get("results", []):
                    result["repo_name"] = repo_name
                add_citations(st.session_state["search_results"].get("results", []))
        except api_client.APIError as error:
            show_api_error(error)

results_payload = st.session_state.get("search_results")

if results_payload and results_payload["repo_name"] == repo_name:
    st.metric("Results", results_payload.get("total_results", 0))

    for result in results_payload.get("results", []):
        with st.container(border=True):
            display_citation_card(result)
            st.progress(float(result["similarity"]), text=f"Similarity {result['similarity']}")
            st.markdown(language_badge(result["language"]), unsafe_allow_html=True)

            st.markdown(
                (
                    f"<mark>Highlighted range: lines "
                    f"{result['start_line']}-{result['end_line']}</mark>"
                ),
                unsafe_allow_html=True,
            )
            preview = "\n".join(
                f"{result['start_line'] + line_index}: {line}"
                for line_index, line in enumerate(result["content"].splitlines()[:20])
            )
            st.code(preview, language=result["language"])
            components.html(
                f"""
                <button
                    style="
                        border: 1px solid #cbd5e1;
                        border-radius: 6px;
                        background: #f8fafc;
                        color: #0f172a;
                        cursor: pointer;
                        font: 14px sans-serif;
                        padding: 7px 12px;
                    "
                    onclick='navigator.clipboard.writeText({json.dumps(result["content"])})'
                >
                    Copy code
                </button>
                """,
                height=44,
            )

            with st.expander("Full snippet"):
                st.code(result["content"], language=result["language"])

            citation_col1, citation_col2 = st.columns(2)
            with citation_col1:
                copy_button(
                    "Copy APA citation",
                    format_citation_apa(result, repo_name),
                    key=f"copy-apa-{result['chunk_id']}",
                )
            with citation_col2:
                copy_button(
                    "Copy MLA citation",
                    format_citation_mla(result, repo_name),
                    key=f"copy-mla-{result['chunk_id']}",
                )
