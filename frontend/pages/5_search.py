import json

import streamlit as st

import api_client
from components.cards import render_empty_state, render_progress_bar, render_stat_card
from components.citations import add_citations, display_citation_card
from components.code_display import render_code_snippet
from custom_styles import get_global_css, page_header, source_card
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error
from utils.citation_formatter import format_citation_apa, format_citation_mla


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Semantic Code Search", "Find relevant code chunks by meaning, not only keywords.", "⌕"),
    unsafe_allow_html=True,
)

if "search_history" not in st.session_state:
    st.session_state["search_history"] = []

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
content_col, insight_col = st.columns([3, 1])

with content_col:
    with st.container(border=True):
        query = st.text_input(
            "Search query",
            placeholder='Search for "authentication middleware"...',
        )
        query_col, topk_col = st.columns([1, 1])
        top_k = query_col.slider("Top-K", min_value=1, max_value=20, value=5)
        similarity_threshold = topk_col.slider(
            "Similarity Threshold",
            min_value=0.0,
            max_value=1.0,
            value=0.0,
            step=0.05,
        )

        sort_by = st.selectbox("Sort by", ["Relevance", "File path", "Language"])
        search_clicked = st.button("Search", type="primary", use_container_width=True)

with insight_col:
    st.markdown(
        """
        <div class="stitch-side-panel">
            <div class="stitch-kicker">Search History</div>
        """,
        unsafe_allow_html=True,
    )
    if st.session_state["search_history"]:
        for recent_query in st.session_state["search_history"][-5:]:
            st.caption(recent_query)
    else:
        st.caption("No searches yet")
    saved_count = len(st.session_state.get("citations", []))
    st.markdown('<div class="stitch-kicker" style="margin-top:14px;">Saved Citations</div>', unsafe_allow_html=True)
    st.caption(f"{saved_count} saved sources")
    st.markdown("</div>", unsafe_allow_html=True)

if search_clicked:
    if len(query.strip()) < 3:
        st.error("Search query must be at least 3 characters long.")
    else:
        try:
            with st.spinner("Searching indexed code chunks..."):
                st.session_state["search_results"] = api_client.search_repo(
                    backend_url(),
                    repo_name,
                    query.strip(),
                    top_k,
                )
                for result in st.session_state["search_results"].get("results", []):
                    result["repo_name"] = repo_name
                add_citations(st.session_state["search_results"].get("results", []))
                st.session_state["search_history"].append(query.strip())
        except api_client.APIError as error:
            show_api_error(error)

results_payload = st.session_state.get("search_results")

if not results_payload or results_payload["repo_name"] != repo_name:
    with content_col:
        st.info("Run a search to inspect matching code chunks.")
    st.stop()

results = [
    result
    for result in results_payload.get("results", [])
    if float(result.get("similarity", 0)) >= similarity_threshold
]

if sort_by == "File path":
    results = sorted(results, key=lambda result: result.get("file_path", ""))
elif sort_by == "Language":
    results = sorted(results, key=lambda result: result.get("language", ""))
else:
    results = sorted(results, key=lambda result: result.get("similarity", 0), reverse=True)

with content_col:
    metric_col1, metric_col2 = st.columns(2)
    with metric_col1:
        render_stat_card("Results", len(results), icon="Matches")
    with metric_col2:
        render_stat_card("Requested", results_payload.get("total_results", 0), icon="Top K")

if not results:
    with content_col:
        render_empty_state("No results at this threshold", "Lower the similarity threshold or try a broader query.")
    st.stop()

with content_col:
    for result in results:
        with st.container(border=True):
            display_citation_card(result)
            render_progress_bar(
                float(result["similarity"]),
                label=f"Similarity {result['similarity']}",
            )

            st.markdown(
                source_card(
                    file_path=result["file_path"],
                    start_line=result["start_line"],
                    end_line=result["end_line"],
                    language=result["language"],
                    similarity=float(result["similarity"]),
                    content=result["content"],
                ),
                unsafe_allow_html=True,
            )

            copy_code_html = f"""
                <button
                    style="
                        border: 1px solid #111827;
                        border-radius: 4px;
                        background: #111827;
                        color: #FFFFFF;
                        cursor: pointer;
                        font: 14px sans-serif;
                        padding: 8px 12px;
                    "
                    onclick='navigator.clipboard.writeText({json.dumps(result["content"])})'
                >
                    Copy code
                </button>
            """
            st.iframe(copy_code_html, height=46)

            with st.expander("Full snippet"):
                render_code_snippet(
                    result["content"],
                    language=result["language"],
                    file_path=result["file_path"],
                    lines=f"{result['start_line']}-{result['end_line']}",
                )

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
