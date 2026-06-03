import streamlit as st

import api_client
from components.citations import (
    add_citations,
    citation_badge,
    display_citations_list,
    format_sources_text,
)
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error


st.title("Chat")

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

repo_name = select_repo("Repository", repos, key="chat-repo")
question = st.text_input("Question", placeholder="How does login work?")
top_k = st.slider("Sources", min_value=1, max_value=20, value=5)

if st.button("Ask Question", type="primary"):
    if len(question.strip()) < 5:
        st.error("Question must be at least 5 characters long.")
    else:
        try:
            with st.spinner("Thinking..."):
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

            sources_to_save = answer.get("search_results") or answer.get("sources", [])
            for source in sources_to_save:
                source["repo_name"] = repo_name
            add_citations(sources_to_save)
            st.session_state["chat_history"].insert(0, answer)
        except api_client.APIError as error:
            show_api_error(error)

history = [
    item
    for item in st.session_state["chat_history"]
    if item["repo_name"] == repo_name
]

for index, item in enumerate(history):
    with st.container(border=True):
        st.subheader(item["question"])
        st.write(item["answer"])
        st.caption(f"Model: {item['model']} · Chunks used: {item['chunks_used']}")

        source_results = item.get("search_results") or []
        fallback_sources = item.get("sources", [])
        sources = source_results or fallback_sources

        st.info(f"Answer based on {len(sources)} code sources")

        inline_badges = [
            citation_badge(
                source["file_path"],
                source["language"],
                source["start_line"],
                source["end_line"],
            )
            for source in sources
        ]

        if inline_badges:
            st.caption(" · ".join(inline_badges))

        if sources:
            copy_button(
                "Copy all sources",
                format_sources_text(sources, item["repo_name"], style="markdown"),
                key=f"copy-chat-sources-{index}",
            )

        st.markdown("Sources")
        display_citations_list(sources)

        for result in source_results:
            with st.expander(
                f"Code snippet: {result['file_path']} "
                f"lines {result['start_line']}-{result['end_line']}"
            ):
                st.code(result["content"], language=result["language"])
