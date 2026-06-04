import csv
import json
from collections import Counter, defaultdict
from io import StringIO

import streamlit as st

import api_client
from components.citations import (
    display_citations_list,
    ensure_citations_state,
    format_sources_text,
    remove_citation,
)
from custom_styles import get_global_css, page_header, stat_card
from ui_helpers import backend_url, copy_button, show_api_error


def _citations_to_csv(items: list[dict]) -> str:
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "repo_name",
            "file_path",
            "language",
            "start_line",
            "end_line",
            "chunk_id",
            "similarity",
        ],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(items)
    return output.getvalue()


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Chat Citations", "Track, export, and revisit code evidence from this session.", "◈"),
    unsafe_allow_html=True,
)
ensure_citations_state()

citations = st.session_state["citations"]

if not citations:
    st.info("No citations saved in this session yet.")
    st.stop()

file_counts = Counter(citation["file_path"] for citation in citations)
repo_names = sorted(
    {
        citation.get("repo_name") or "repository"
        for citation in citations
    }
)
repo_name = repo_names[0]

col1, col2, col3 = st.columns(3)
col1.markdown(stat_card("Saved citations", str(len(citations)), "✨"), unsafe_allow_html=True)
col2.markdown(stat_card("Files cited", str(len(file_counts)), "📄"), unsafe_allow_html=True)
col3.markdown(stat_card("Most cited", file_counts.most_common(1)[0][0], "Top"), unsafe_allow_html=True)

copy_button(
    "Copy all citations",
    format_sources_text(citations, repo_name, style="markdown"),
    key="copy-all-citations-history",
)

export_json = json.dumps(citations, indent=2)
export_csv = _citations_to_csv(citations)

download_col1, download_col2 = st.columns(2)
download_col1.download_button(
    "Export JSON",
    export_json,
    file_name="citations.json",
    mime="application/json",
)
download_col2.download_button(
    "Export CSV",
    export_csv,
    file_name="citations.csv",
    mime="text/csv",
)

selected_export_repo = st.selectbox("Repository for export", repo_names)
chunk_ids = [
    citation["chunk_id"]
    for citation in citations
    if citation.get("chunk_id")
    and (citation.get("repo_name") or "repository") == selected_export_repo
]

if chunk_ids:
    st.subheader("Backend Export")
    export_format = st.selectbox("Format", ["json", "csv", "txt"])

    if st.button("Create backend export"):
        try:
            export_payload = api_client.export_citations(
                backend_url(),
                chunk_ids=chunk_ids,
                export_format=export_format,
                repo_name=selected_export_repo,
            )
            st.session_state["citation_export"] = export_payload
        except api_client.APIError as error:
            show_api_error(error)

    export_payload = st.session_state.get("citation_export")

    if export_payload:
        copy_button(
            "Copy backend export",
            export_payload["content"],
            key="copy-backend-citation-export",
        )
        st.download_button(
            "Download backend export",
            export_payload["content"],
            file_name=f"citations.{export_payload['format']}",
        )

st.subheader("Most Cited Files")

for file_path, count in file_counts.most_common():
    st.caption(f"{file_path} · Cited in {count} answers")

st.subheader("Grouped by File")
grouped = defaultdict(list)

for citation in citations:
    grouped[citation["file_path"]].append(citation)

for file_path, file_citations in grouped.items():
    with st.expander(f"{file_path} · {len(file_citations)} citations"):
        display_citations_list(file_citations)

st.subheader("Manage Citations")

for citation in citations:
    label = (
        f"{citation['file_path']} lines "
        f"{citation['start_line']}-{citation['end_line']}"
    )

    if st.button(f"Remove {label}", key=f"history-remove-{label}"):
        remove_citation(citation)
        st.rerun()
