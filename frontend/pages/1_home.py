import streamlit as st

import api_client
from ui_helpers import backend_url, render_repo_metrics, show_api_error


st.title("Codebase Intelligence Assistant")

repo_url = st.text_input(
    "GitHub repository URL",
    placeholder="https://github.com/user/repo.git",
)

import_clicked = st.button("Import Repository", type="primary")

if import_clicked:
    if not repo_url.strip():
        st.error("Enter a GitHub repository URL.")
    else:
        try:
            with st.status("Importing...", expanded=True) as status:
                import_result = api_client.import_repo(backend_url(), repo_url.strip())
                repo_name = import_result["repo_name"]
                st.write(f"Imported {repo_name}")

                status.update(label="Indexing...", state="running")
                index_result = api_client.index_repo(backend_url(), repo_name)
                st.write(f"Indexed {index_result['total_chunks']} chunks")

                status.update(label="Ready!", state="complete")

            st.session_state["selected_repo"] = repo_name
            st.session_state["last_import"] = {
                "repo_name": repo_name,
                "total_files": index_result["total_files"],
                "total_chunks": index_result["total_chunks"],
            }
        except api_client.APIError as error:
            show_api_error(error)

last_import = st.session_state.get("last_import")

if last_import:
    st.subheader("Repository Details")
    render_repo_metrics(
        repo_name=last_import["repo_name"],
        total_files=last_import["total_files"],
        total_chunks=last_import["total_chunks"],
    )

    if st.button("Open Chat"):
        st.switch_page("pages/4_chat.py")

    if st.button("Open Setup Guide"):
        st.session_state["selected_repo"] = last_import["repo_name"]
        st.switch_page("pages/11_setup_guide.py")
