from collections import Counter
from pathlib import Path
from typing import Any

import streamlit as st

from ui_helpers import copy_button, file_icon, language_badge
from utils.citation_formatter import (
    format_citation_apa,
    format_citation_markdown,
    format_citation_mla,
)


def display_citation_card(source: dict) -> None:
    """Display one interactive citation card."""
    normalized = normalize_source(source)
    citation_key = get_citation_key(normalized)
    render_key = source.get("_render_key") or f"{citation_key}-{id(source)}"
    icon = file_icon(normalized["language"])
    file_name = Path(normalized["file_path"]).name
    line_range = f"lines {normalized['start_line']}-{normalized['end_line']}"

    with st.container(border=True):
        top_left, top_right = st.columns([4, 2])
        top_left.markdown(
            (
                f'<span title="{normalized["file_path"]}">'
                f"**{icon} {file_name}**"
                f"</span>"
            ),
            unsafe_allow_html=True,
        )
        top_left.caption(f"{normalized['file_path']} · {line_range}")
        top_left.markdown(language_badge(normalized["language"]), unsafe_allow_html=True)

        if normalized.get("similarity") is not None:
            top_right.metric("Similarity", normalized["similarity"])

        action_col1, action_col2 = st.columns([1, 1])

        with action_col1:
            copy_button(
                "Copy path",
                normalized["file_path"],
                key=f"copy-path-{render_key}",
            )

        if action_col2.button("Open file", key=f"open-file-{render_key}"):
            if normalized.get("repo_name"):
                st.session_state["selected_repo"] = normalized["repo_name"]
            st.session_state["selected_file_path"] = normalized["file_path"]
            st.switch_page("pages/3_files.py")

        if is_saved_citation(normalized):
            if st.button("Remove from history", key=f"remove-citation-{render_key}"):
                remove_citation(normalized)
                st.rerun()
        else:
            if st.button("Save citation", key=f"save-citation-{render_key}"):
                add_citation(normalized)
                st.rerun()


def display_citations_list(sources: list[dict]) -> None:
    """Display citations sorted by relevance and grouped with file counts."""
    normalized_sources = [normalize_source(source) for source in sources]
    sorted_sources = sorted(
        normalized_sources,
        key=lambda source: source.get("similarity") or 0,
        reverse=True,
    )
    file_counts = Counter(source["file_path"] for source in sorted_sources)

    if not sorted_sources:
        st.info("No citations yet.")
        return

    st.caption(
        " · ".join(
            f"{file_path}: {count}"
            for file_path, count in file_counts.most_common()
        )
    )

    for index, source in enumerate(sorted_sources):
        source_with_key = {
            **source,
            "_render_key": f"{id(sorted_sources)}-{index}-{get_citation_key(source)}",
        }
        display_citation_card(source_with_key)


def citation_badge(file_path: str, language: str, start_line: int = 0, end_line: int = 0) -> str:
    """Return compact citation text for inline use."""
    file_name = Path(file_path).name
    range_text = f"lines {start_line}-{end_line}" if start_line and end_line else "source"
    return f"{file_icon(language)} {file_name} ({range_text})"


def ensure_citations_state() -> None:
    if "citations" not in st.session_state:
        st.session_state["citations"] = []


def add_citation(source: dict) -> None:
    ensure_citations_state()
    normalized = normalize_source(source)

    if not is_saved_citation(normalized):
        st.session_state["citations"].append(normalized)


def add_citations(sources: list[dict]) -> None:
    for source in sources:
        add_citation(source)


def remove_citation(source: dict) -> None:
    ensure_citations_state()
    target_key = get_citation_key(source)
    st.session_state["citations"] = [
        citation
        for citation in st.session_state["citations"]
        if get_citation_key(citation) != target_key
    ]


def is_saved_citation(source: dict) -> bool:
    ensure_citations_state()
    target_key = get_citation_key(source)
    return any(
        get_citation_key(citation) == target_key
        for citation in st.session_state["citations"]
    )


def get_citation_key(source: dict) -> str:
    normalized = normalize_source(source)
    return (
        f"{normalized.get('repo_name', '')}|{normalized['file_path']}|"
        f"{normalized['start_line']}|{normalized['end_line']}"
    )


def normalize_source(source: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo_name": source.get("repo_name") or st.session_state.get("selected_repo"),
        "file_path": source.get("file_path", ""),
        "language": source.get("language", "text"),
        "start_line": int(source.get("start_line", 0)),
        "end_line": int(source.get("end_line", 0)),
        "content": source.get("content"),
        "chunk_id": source.get("chunk_id"),
        "similarity": source.get("similarity"),
    }


def format_sources_text(sources: list[dict], repo_name: str, style: str = "markdown") -> str:
    formatted = []

    for source in sources:
        normalized = normalize_source(source)

        if style == "apa":
            formatted.append(format_citation_apa(normalized, repo_name))
        elif style == "mla":
            formatted.append(format_citation_mla(normalized, repo_name))
        else:
            formatted.append(format_citation_markdown(normalized))

    return "\n".join(formatted)
