import streamlit as st

import api_client
from custom_styles import get_global_css, page_header, stat_card
from ui_helpers import backend_url, language_badge, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Repository File Browser", "Inspect indexed source files using the repository grid style.", "□"),
    unsafe_allow_html=True,
)

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

repo_name = select_repo("Repository", repos, key="files-repo")
selected_file_path = st.session_state.get("selected_file_path", "")
filter_text = st.text_input(
    "Filter files",
    value=selected_file_path,
    placeholder="auth.py, routes, README",
)

try:
    files_payload = api_client.list_files(backend_url(), repo_name)
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

files = files_payload.get("files", [])

if filter_text.strip():
    needle = filter_text.strip().lower()
    files = [file for file in files if needle in file["file_path"].lower()]

left, right = st.columns(2)
left.markdown(stat_card("Files", str(len(files)), "📄"), unsafe_allow_html=True)
right.markdown(
    stat_card("Skipped", str(files_payload.get("skipped_files", 0)), "⏭"),
    unsafe_allow_html=True,
)

citations = st.session_state.get("citations", [])
cited_counts = {}

for citation in citations:
    cited_counts[citation["file_path"]] = cited_counts.get(citation["file_path"], 0) + 1

for file_data in files:
    title = f"{file_data['file_path']} ({file_data['total_lines']} lines)"
    cited_count = cited_counts.get(file_data["file_path"], 0)

    if cited_count:
        title = f"{title} · cited {cited_count} times"

    with st.expander(title):
        st.markdown(language_badge(file_data["language"]), unsafe_allow_html=True)
        if cited_count:
            st.caption(f"Cited {cited_count} times in answers")
        st.code(
            file_data.get("content") or "Content unavailable.",
            language=file_data["language"],
        )
